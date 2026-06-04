"""Basit TR/EN arayuz cevirisi. Tum gorunur metinler burada.

Kullanim:
    import i18n
    i18n.set_lang("en")
    i18n.t("btn_listen")
    i18n.t("status_listening", name="Hoparlor", sr=48000, src="loopback")
"""

_LANG = "tr"

S = {
    "tr": {
        "title": "  Asistan",
        "btn_listen": "Dinle",
        "btn_recording": "● Kayit",
        "btn_auto_on": "Auto ON",
        "btn_auto_off": "Auto OFF",
        "lbl_question": "SORU",
        "lbl_answer": "CEVAP",
        "hint": "Ctrl+Alt+D dinle/bitir   ·   Ctrl+Alt+A cevapla   ·   "
                "Ctrl+Alt+S oto   ·   Ctrl+Alt+H gizle   ·   Ctrl+Alt+Q cikis",
        "status_starting": "Baslatiliyor...",
        "status_loading_models": "Modeller yukleniyor...",
        "status_whisper_loading": 'Whisper "{model}" yukleniyor ({device}/{compute})...',
        "status_gpu_fail": "GPU yuklenemedi ({err}); CPU'ya geciliyor...",
        "status_whisper_ready": "Whisper hazir.",
        "status_listening": "Dinleniyor: {name} @ {sr}Hz [{src}]",
        "status_recording": "Soru dinleniyor... bitince tekrar bas (Ctrl+Alt+D)",
        "status_answering": "Cevaplaniyor...",
        "status_no_audio": "Ses alinamadi (once bilgisayardan ses gelmeli).",
        "status_auto_on": "Otomatik cevap: ACIK",
        "status_auto_off": "Otomatik cevap: KAPALI",
        "status_stt_error": "STT hata: {err}",
        "status_init_error": "HATA (baslatma): {err}",
        "status_hotkey_error": "Kisayollar yuklenemedi: {err}",
        "answer_llm_error": "[LLM hatasi: {err}]\n\nGroq/anahtar calisiyor mu? "
                            "config.json > llm ayarlarini kontrol et.",
    },
    "en": {
        "title": "  Assistant",
        "btn_listen": "Listen",
        "btn_recording": "● Rec",
        "btn_auto_on": "Auto ON",
        "btn_auto_off": "Auto OFF",
        "lbl_question": "QUESTION",
        "lbl_answer": "ANSWER",
        "hint": "Ctrl+Alt+D listen/finish   ·   Ctrl+Alt+A answer   ·   "
                "Ctrl+Alt+S auto   ·   Ctrl+Alt+H hide   ·   Ctrl+Alt+Q quit",
        "status_starting": "Starting...",
        "status_loading_models": "Loading models...",
        "status_whisper_loading": 'Loading Whisper "{model}" ({device}/{compute})...',
        "status_gpu_fail": "GPU failed ({err}); falling back to CPU...",
        "status_whisper_ready": "Whisper ready.",
        "status_listening": "Listening: {name} @ {sr}Hz [{src}]",
        "status_recording": "Listening for question... press again to finish (Ctrl+Alt+D)",
        "status_answering": "Answering...",
        "status_no_audio": "No audio captured (play some sound first).",
        "status_auto_on": "Auto answer: ON",
        "status_auto_off": "Auto answer: OFF",
        "status_stt_error": "STT error: {err}",
        "status_init_error": "ERROR (startup): {err}",
        "status_hotkey_error": "Hotkeys failed to load: {err}",
        "answer_llm_error": "[LLM error: {err}]\n\nIs Groq/your key working? "
                            "Check the llm settings in config.json.",
    },
}


def set_lang(lang):
    global _LANG
    if lang in S:
        _LANG = lang


def get_lang():
    return _LANG


def other_lang():
    """Gecis yapilacak diger dil (buton uzerinde gosterilir)."""
    return "en" if _LANG == "tr" else "tr"


def t(key, **kw):
    s = S.get(_LANG, S["tr"]).get(key) or S["tr"].get(key, key)
    try:
        return s.format(**kw) if kw else s
    except Exception:
        return s
