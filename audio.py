"""Ses yakalama + VAD ile konusma parcalama (utterance segmentation).

Windows WASAPI loopback icin PyAudioWPatch kullanir.
- "loopback": sistem sesini yakalar (online toplanti/ders sesi hoparlorden/kulaktan gelir).
- "mic": mikrofonu yakalar (ayni ortamda, yuz yuze ders icin).
Cikti: her tamamlanan konusma parcasi 16kHz mono float32 olarak on_utterance callback'ine verilir.
"""
import queue
import threading

import numpy as np
import pyaudiowpatch as pyaudio
import webrtcvad

TARGET_SR = 16000
FRAME_MS = 30  # webrtcvad 10/20/30 ms destekler


def list_devices():
    """Kullanilabilir ses cihazlarini yazdirir (tani amacli)."""
    p = pyaudio.PyAudio()
    print("=== Giris (mic) cihazlari ===")
    for i in range(p.get_device_count()):
        d = p.get_device_info_by_index(i)
        if d.get("maxInputChannels", 0) > 0:
            print(f"  [{i}] {d['name']}  ({int(d['defaultSampleRate'])}Hz)")
    print("\n=== Loopback (sistem sesi) cihazlari ===")
    for d in p.get_loopback_device_info_generator():
        print(f"  [{d['index']}] {d['name']}  ({int(d['defaultSampleRate'])}Hz)")
    p.terminate()


def _find_loopback(p, name_filter=None):
    """Varsayilan hoparlorun loopback kopyasini (veya isim filtresine uyani) bulur."""
    if name_filter:
        for d in p.get_loopback_device_info_generator():
            if name_filter.lower() in d["name"].lower():
                return d
    wasapi = p.get_host_api_info_by_type(pyaudio.paWASAPI)
    spk = p.get_device_info_by_index(wasapi["defaultOutputDevice"])
    if spk.get("isLoopbackDevice", False):
        return spk
    for d in p.get_loopback_device_info_generator():
        if spk["name"] in d["name"]:
            return d
    # son care: ilk loopback cihazi
    for d in p.get_loopback_device_info_generator():
        return d
    raise RuntimeError("Loopback cihazi bulunamadi.")


def _find_input(p, name_filter=None):
    if name_filter:
        for i in range(p.get_device_count()):
            d = p.get_device_info_by_index(i)
            if d.get("maxInputChannels", 0) > 0 and name_filter.lower() in d["name"].lower():
                return d
    return p.get_device_info_by_index(p.get_default_input_device_info()["index"])


def resample_to_16k(x, orig_sr):
    if orig_sr == TARGET_SR or len(x) == 0:
        return x.astype(np.float32)
    n_out = int(round(len(x) * TARGET_SR / orig_sr))
    if n_out <= 1:
        return np.zeros(0, dtype=np.float32)
    t_in = np.linspace(0.0, 1.0, num=len(x), endpoint=False)
    t_out = np.linspace(0.0, 1.0, num=n_out, endpoint=False)
    return np.interp(t_out, t_in, x).astype(np.float32)


class VADSegmenter:
    """16kHz mono float32 akisini alir, sessizlikle ayrilan konusma parcalari uretir."""

    def __init__(self, aggressiveness=2, silence_ms=700, min_ms=400, max_ms=15000):
        self.vad = webrtcvad.Vad(int(aggressiveness))
        self.frame_len = int(TARGET_SR * FRAME_MS / 1000)  # 480 ornek
        self.silence_frames = max(1, silence_ms // FRAME_MS)
        self.min_frames = max(1, min_ms // FRAME_MS)
        self.max_frames = max(1, max_ms // FRAME_MS)
        self.buf = np.zeros(0, dtype=np.float32)
        self.triggered = False
        self.voiced = []
        self.num_silence = 0

    def _is_speech(self, frame):
        pcm16 = (np.clip(frame, -1.0, 1.0) * 32767).astype(np.int16).tobytes()
        try:
            return self.vad.is_speech(pcm16, TARGET_SR)
        except Exception:
            return False

    def add(self, samples):
        out = []
        self.buf = np.concatenate([self.buf, samples])
        while len(self.buf) >= self.frame_len:
            frame = self.buf[:self.frame_len]
            self.buf = self.buf[self.frame_len:]
            speech = self._is_speech(frame)
            if not self.triggered:
                if speech:
                    self.triggered = True
                    self.voiced = [frame]
                    self.num_silence = 0
            else:
                self.voiced.append(frame)
                if speech:
                    self.num_silence = 0
                else:
                    self.num_silence += 1
                end = (self.num_silence >= self.silence_frames
                       or len(self.voiced) >= self.max_frames)
                if end:
                    voiced_count = len(self.voiced) - self.num_silence
                    utt = np.concatenate(self.voiced)
                    self.triggered = False
                    self.voiced = []
                    self.num_silence = 0
                    if voiced_count >= self.min_frames:
                        out.append(utt)
        return out


class AudioCapture:
    def __init__(self, cfg, on_utterance, on_status=None):
        self.cfg = cfg
        self.on_utterance = on_utterance
        self.on_status = on_status or (lambda *a, **k: None)
        self.source = cfg.get("source", "loopback")
        self.raw_q = queue.Queue()
        self.running = False
        self.p = None
        self.stream = None
        self.sr = TARGET_SR
        self.channels = 1

    def _callback(self, in_data, frame_count, time_info, status):
        audio = np.frombuffer(in_data, dtype=np.int16).astype(np.float32) / 32768.0
        if self.channels > 1:
            audio = audio.reshape(-1, self.channels).mean(axis=1)
        self.raw_q.put(audio)
        return (None, pyaudio.paContinue)

    def _open(self):
        self.p = pyaudio.PyAudio()
        if self.source == "loopback":
            dev = _find_loopback(self.p, self.cfg.get("device"))
        else:
            dev = _find_input(self.p, self.cfg.get("device"))
        self.sr = int(dev["defaultSampleRate"])
        self.channels = max(1, int(dev["maxInputChannels"]))
        self.stream = self.p.open(
            format=pyaudio.paInt16,
            channels=self.channels,
            rate=self.sr,
            input=True,
            input_device_index=dev["index"],
            frames_per_buffer=int(self.sr * FRAME_MS / 1000),
            stream_callback=self._callback,
        )
        return dev

    def _process(self):
        seg = VADSegmenter(
            aggressiveness=self.cfg.get("vad_aggressiveness", 2),
            silence_ms=self.cfg.get("silence_ms", 700),
            min_ms=self.cfg.get("min_utterance_ms", 400),
            max_ms=self.cfg.get("max_utterance_ms", 15000))
        while self.running:
            try:
                mono = self.raw_q.get(timeout=0.5)
            except queue.Empty:
                continue
            x = resample_to_16k(mono, self.sr)
            for utt in seg.add(x):
                self.on_utterance(utt)

    def start(self):
        dev = self._open()
        self.running = True
        threading.Thread(target=self._process, daemon=True).start()
        self.stream.start_stream()
        src = "loopback" if self.source == "loopback" else "mic"
        self.on_status("status_listening", name=dev["name"], sr=self.sr, src=src)

    def stop(self):
        self.running = False
        try:
            self.stream.stop_stream()
            self.stream.close()
        except Exception:
            pass
        try:
            self.p.terminate()
        except Exception:
            pass


if __name__ == "__main__":
    list_devices()
