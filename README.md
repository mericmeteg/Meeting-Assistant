# Meeting / Lecture Assistant

Listens to what's being said in online meetings or in‑person lectures, **transcribes** the speech (Whisper), asks an **LLM**, and shows the answer in an **always‑on‑top translucent window**.

Runs **fully local** (no internet needed) or connects to a **cloud LLM** — you just edit `config.json`.

<p align="center">
  <img src="docs/screenshot.png" alt="Screenshot" width="420">
</p>

> **Responsible use:** This tool is meant for following along in meetings/lectures, taking notes, reviewing/studying and accessibility. Using it during a proctored exam may violate academic‑integrity rules — that's on you.

---

## Architecture

```
 Audio (system / loopback  OR  microphone)
        │
        ▼
  VAD segmentation   (audio.py)     → splits speech into utterances by silence
        │
        ▼
  Whisper STT        (transcribe.py) → text  → shown as "QUESTION"
        │ (if it looks like a question / or triggered manually)
        ▼
  LLM (Groq/cloud/local) (llm.py)   → streaming answer → shown as "ANSWER"
```

| File | Role |
|------|------|
| `audio.py` | Audio capture (WASAPI loopback / microphone) + VAD segmentation |
| `transcribe.py` | Speech‑to‑text with faster‑whisper (falls back to CPU if no GPU) |
| `llm.py` | OpenAI‑compatible LLM client (Groq, OpenAI, Ollama, Gemini…) |
| `overlay.py` / `i18n.py` | Translucent always‑on‑top modern window (customtkinter) + TR/EN UI translations |
| `main.py` | Glue program that ties everything together |
| `config.example.json` | Settings template (copy → `config.json`) |

---

## Requirements

- **Windows** (system‑audio loopback is Windows‑only)
- **Python 3.11** ([python.org](https://www.python.org/downloads/release/python-3119/) or `winget install Python.Python.3.11`)
- An API key for a cloud LLM (free **Groq** by default) — or a local LLM via Ollama
- *(Optional)* an NVIDIA GPU for fast, accurate transcription

---

## Setup

1. **Create your settings file:** copy `config.example.json` to `config.json` and put your API key in it (step 3). `config.json` is git‑ignored so your key stays private.
   ```
   copy config.example.json config.json
   ```

2. **Install dependencies** (virtual env + packages):
   ```
   setup.bat
   ```

3. **Add your API key** — `config.json` > `llm`. Default is **Groq** (free, fast, no credit card):
   - [console.groq.com](https://console.groq.com) → API Keys → Create → copy the `gsk_...` key.
   - Paste it over `"api_key": "PUT_YOUR_API_KEY_HERE"`.

   Any OpenAI‑compatible provider works too — just change `base_url` / `model` / `api_key`:
   | Provider | base_url | example model |
   |----------|----------|---------------|
   | Groq | `https://api.groq.com/openai/v1` | `llama-3.3-70b-versatile` |
   | OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
   | Ollama (local) | `http://localhost:11434/v1` | `qwen2.5:7b` |
   | Gemini | `https://generativelanguage.googleapis.com/v1beta/openai/` | `gemini-2.0-flash` |

4. **(Optional, recommended) GPU** — to run Whisper on an NVIDIA card:
   ```
   .venv\Scripts\activate
   pip install nvidia-cublas-cu12 nvidia-cudnn-cu12 nvidia-cuda-runtime-cu12
   ```
   - Needs an up‑to‑date NVIDIA driver (CUDA 12+). Old driver → "CUDA driver version insufficient" → update the driver.
   - DLL paths are wired up automatically (`_add_cuda_dlls` in `transcribe.py`).
   - If there's no GPU / it fails, the app automatically falls back to CPU (`config`: `"device": "cpu"`, `"compute_type": "int8"`, `"model": "base"`).

---

## Run

```
run.bat
```

On first launch the Whisper model is downloaded (one time). A translucent window appears top‑right; drag it by the title bar.

### Hotkeys
| Key | Action |
|-----|--------|
| `Ctrl+Alt+D` | **Listen/Record:** press → start listening for the question, press again → answer |
| `Ctrl+Alt+A` | Send the last utterance to the LLM (manual answer) |
| `Ctrl+Alt+S` | Toggle auto‑answer on/off |
| `Ctrl+Alt+H` | Hide/show the window |
| `Ctrl+Alt+Q` | Quit |

The **Answer / Listen / Auto / ✕** buttons in the window do the same.

### UI language (TR / EN)
The **language button** in the title bar (left of Listen) switches the whole interface between Turkish and English — buttons, QUESTION/ANSWER headers, status messages and the hint line. The badge shows the language you'll switch *to*. Startup language: `config.json` > `ui_language` (`"tr"` / `"en"`).

> Note: the language button only translates the **interface**. LLM answers already come back in the **question's language** automatically, regardless of UI language.

### "Listen" mode (press first, then capture the question)
Right before the teacher asks something, press **Listen** (or `Ctrl+Alt+D`) → the button turns red "● Rec" and starts listening. When the question is done, **press again** → it sends everything heard so far as one question and answers it. Great for multi‑sentence questions; gives you full control vs. auto mode.

### Audio source
`config.json` > `audio` > `source`:
- `"loopback"` → **online meeting/lecture** audio (Zoom, Meet, Teams, YouTube…). Captures what comes out of your speakers/headphones.
- `"mic"` → **in‑person lecture** (captures room audio via microphone).

To pick a specific device, list devices first (`devices.bat`), then set `config.json` > `audio` > `device` to part of the device name (`null` = default).

---

## Tuning (`config.json`)

- `whisper.model`: `tiny` / `base` / `small` / `medium` / `large-v3`. Bigger = more accurate but slower. On GPU, `small`–`medium` is a good balance.
- `whisper.language`: `null` = auto‑detect (best for mixed TR/EN), or pin `"tr"` / `"en"` for slightly faster/more accurate results.
- `whisper.beam_size`: higher = more accurate, slightly slower (cheap on GPU).
- `audio.silence_ms`: silence needed to consider a sentence "finished". Increase if it splits too eagerly.
- `audio.vad_aggressiveness`: 0–3. Use 3 in noisy environments.
- `llm.auto_answer`: if `true`, anything that looks like a question is answered automatically. If `false`, only manual (`Ctrl+Alt+A` / Listen).
- `overlay.opacity`: 0–1 translucency.

---

## Troubleshooting

- **"WASAPI host API not found"** → Windows only; loopback isn't available elsewhere.
- **`[LLM error]` instead of an answer** → wrong/expired API key, or the provider/model is unavailable. Check `config.json` > `llm`.
- **GPU error / cudnn** → `pip install nvidia-cublas-cu12 nvidia-cudnn-cu12 nvidia-cuda-runtime-cu12`, update the NVIDIA driver, or set `"device": "cpu"`, `"compute_type": "int8"` in config.
- **Hotkeys don't work** → the `keyboard` library may need admin rights on some systems; run `run.bat` as administrator.
- **No audio (QUESTION stays empty)** → make sure sound is actually playing through your speakers/headphones; use `devices.bat` to find and set the right device.

---

## License

MIT — see [LICENSE](LICENSE).
