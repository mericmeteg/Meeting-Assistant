"""faster-whisper ile konusmadan metne (STT). GPU varsa CUDA, yoksa CPU'ya duser."""
import os


def _add_cuda_dlls():
    """venv icindeki nvidia (cublas/cudnn/nvrtc) DLL'lerini Windows DLL arama yoluna ekler."""
    try:
        import nvidia
        base = list(nvidia.__path__)[0]  # nvidia namespace package (__file__ is None)
    except Exception:
        return
    dirs = []
    for sub in ("cuda_runtime", "cublas", "cudnn", "cuda_nvrtc"):
        d = os.path.join(base, sub, "bin")
        if os.path.isdir(d):
            dirs.append(d)
            try:
                os.add_dll_directory(d)
            except Exception:
                pass
    # ctranslate2 kendi ic LoadLibrary'sini kullaniyor; o da PATH'e bakar
    if dirs:
        os.environ["PATH"] = os.pathsep.join(dirs) + os.pathsep + os.environ.get("PATH", "")


class Transcriber:
    def __init__(self, cfg, status=lambda *a, **k: None):
        _add_cuda_dlls()
        from faster_whisper import WhisperModel
        model = cfg.get("model", "small")
        device = cfg.get("device", "cuda")
        compute = cfg.get("compute_type", "float16")
        self.language = cfg.get("language")  # None = otomatik dil algila
        self.beam_size = cfg.get("beam_size", 5)
        try:
            status("status_whisper_loading", model=model, device=device, compute=compute)
            self.model = WhisperModel(model, device=device, compute_type=compute)
        except Exception as e:
            status("status_gpu_fail", err=e)
            self.model = WhisperModel(model, device="cpu", compute_type="int8")
        status("status_whisper_ready")

    def transcribe(self, audio_16k_f32):
        segments, info = self.model.transcribe(
            audio_16k_f32,
            language=self.language,
            beam_size=self.beam_size,
            vad_filter=False,
            condition_on_previous_text=False)
        text = "".join(s.text for s in segments).strip()
        return text, info.language
