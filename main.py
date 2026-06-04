"""Toplanti/ders asistani — sesi dinle, soruyu metne cevir, LLM ile cevapla, ekranda goster.

Akis:
  ses (loopback/mic) -> VAD ile parcala -> Whisper STT -> ekranda 'SORU'
  -> (soru gibiyse veya elle tetiklenirse) LLM -> ekranda akan 'CEVAP'
"""
import json
import os
import re
import threading

import i18n
from audio import AudioCapture
from overlay import Overlay

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

_TR_Q = ["mi", "mı", "mu", "mü", "ne ", "neden", "nicin", "niçin", "nasil", "nasıl",
         "nedir", "kim", "hangi", "kac", "kaç", "nerede", "ne zaman", "acikla",
         "açıkla", "tanimla", "tanımla", "soyle", "söyle", "anlat"]
_EN_Q = ["what", "why", "how", "when", "where", "who", "which", "explain",
         "define", "describe", "tell me", "list ", "give "]


def looks_like_question(text):
    t = " " + text.strip().lower() + " "
    if "?" in t:
        return True
    return any(w in t for w in _TR_Q + _EN_Q)


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


class App:
    def __init__(self, cfg):
        self.cfg = cfg
        i18n.set_lang(cfg.get("ui_language", "tr"))  # baslangic arayuz dili
        self.overlay = Overlay(cfg["overlay"])
        self.overlay.on_toggle_auto = self.toggle_auto
        self.overlay.on_answer_last = self.answer_last
        self.overlay.on_toggle_record = self.toggle_record
        self.overlay.on_quit = self.quit
        self.overlay.on_lang_change = self._on_lang_change
        self.auto = cfg["llm"].get("auto_answer", True)
        self.transcriber = None
        self.llm = None
        self.audio = None
        self.last_text = ""
        self.armed = False       # "Dinle" modu acik mi
        self.captured = []       # kayit sirasinda biriken metin parcalari
        self._pending = None
        self._status = None      # son durum mesaji (key, kwargs) - dil degisince yenilenir
        self._lock = threading.Lock()
        self._evt = threading.Event()

    def set_status(self, key, **kw):
        """Durum mesajini i18n anahtariyla yazar ve dil degisimi icin saklar."""
        self._status = (key, kw)
        self.overlay.post("status", i18n.t(key, **kw))

    def _on_lang_change(self, lang):
        if self._status:
            key, kw = self._status
            self.overlay.post("status", i18n.t(key, **kw))

    # ---------- yasam dongusu ----------
    def start(self):
        self.overlay.post("auto", self.auto)
        threading.Thread(target=self._load_models, daemon=True).start()
        threading.Thread(target=self._llm_worker, daemon=True).start()
        self._setup_hotkeys()
        self.overlay.run()  # ana thread bloklanir (Tkinter)

    def _load_models(self):
        try:
            from transcribe import Transcriber
            from llm import LLM
            self.set_status("status_loading_models")
            self.transcriber = Transcriber(self.cfg["whisper"], status=self.set_status)
            self.llm = LLM(self.cfg["llm"])
            self.audio = AudioCapture(
                self.cfg["audio"],
                on_utterance=self.on_utterance,
                on_status=self.set_status)
            self.audio.start()
        except Exception as e:
            self.set_status("status_init_error", err=e)

    # ---------- ses -> metin ----------
    def on_utterance(self, audio_16k):
        if not self.transcriber:
            return
        try:
            text, _lang = self.transcriber.transcribe(audio_16k)
        except Exception as e:
            self.set_status("status_stt_error", err=e)
            return
        text = re.sub(r"\s+", " ", text).strip()
        if len(text) < 2:
            return
        self.last_text = text
        # "Dinle" modu acikken cevaplama; metni biriktir, kullanici bitirince gonder
        if self.armed:
            self.captured.append(text)
            self.overlay.post("question", " ".join(self.captured))
            return
        self.overlay.post("question", text)
        if self.auto and looks_like_question(text):
            self._enqueue(text)

    # ---------- LLM ----------
    def answer_last(self):
        if self.last_text:
            self._enqueue(self.last_text)

    def _enqueue(self, text):
        with self._lock:
            self._pending = text
        self._evt.set()

    def _llm_worker(self):
        while True:
            self._evt.wait()
            self._evt.clear()
            with self._lock:
                q = self._pending
                self._pending = None
            if not q or not self.llm:
                continue
            self.overlay.post("answer_set", "...")
            try:
                first = True
                for delta in self.llm.answer_stream(q):
                    if self._evt.is_set():
                        break  # daha yeni soru geldi, ona gec
                    if first:
                        self.overlay.post("answer_clear", None)
                        first = False
                    self.overlay.post("answer_append", delta)
            except Exception as e:
                self.overlay.post("answer_set", i18n.t("answer_llm_error", err=e))

    # ---------- kontroller ----------
    def toggle_record(self):
        """Dinle/Kayit modu: bas -> sistem sesini dinlemeye basla, tekrar bas -> cevapla."""
        self.armed = not self.armed
        if self.armed:
            self.captured = []
            self.overlay.post("record", True)
            self.overlay.post("question", "")
            self.overlay.post("answer_set", "")
            self.set_status("status_recording")
        else:
            self.overlay.post("record", False)
            text = " ".join(self.captured).strip()
            if text:
                self.overlay.post("question", text)
                self.set_status("status_answering")
                self._enqueue(text)
            else:
                self.set_status("status_no_audio")

    def toggle_auto(self):
        self.auto = not self.auto
        self.overlay.post("auto", self.auto)
        self.set_status("status_auto_on" if self.auto else "status_auto_off")

    def quit(self):
        try:
            if self.audio:
                self.audio.stop()
        except Exception:
            pass
        self.overlay.destroy()
        os._exit(0)

    def _setup_hotkeys(self):
        try:
            import keyboard
            hk = self.cfg.get("hotkeys", {})
            keyboard.add_hotkey(hk.get("answer_last", "ctrl+alt+a"), self.answer_last)
            keyboard.add_hotkey(hk.get("record_next", "ctrl+alt+d"), self.toggle_record)
            keyboard.add_hotkey(hk.get("toggle_auto", "ctrl+alt+s"), self.toggle_auto)
            keyboard.add_hotkey(hk.get("hide_show", "ctrl+alt+h"), self.overlay.toggle_visible)
            keyboard.add_hotkey(hk.get("quit", "ctrl+alt+q"), self.quit)
        except Exception as e:
            self.set_status("status_hotkey_error", err=e)


if __name__ == "__main__":
    App(load_config()).start()
