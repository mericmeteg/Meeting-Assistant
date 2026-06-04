# Toplantı / Ders Asistanı

Online toplantılarda veya yüz yüze derslerde konuşulanı **dinler**, konuşmayı **metne çevirir** (Whisper), soruları bir **LLM**'e sorar ve cevabı ekranda **her zaman üstte duran şeffaf bir pencerede** gösterir.

Tamamen yerel çalışabilir (internet gerekmez) ya da bulut bir LLM'e bağlanabilir — sadece `config.json`'ı değiştirirsin.

<p align="center">
  <img src="docs/screenshot.png" alt="Ekran görüntüsü" width="420">
</p>

> **Sorumlu kullanım:** Bu araç dersleri/toplantıları takip etmek, not almak, tekrar/çalışma ve erişilebilirlik içindir. Notlu/gözetimli (proctored) bir sınav sırasında kullanmak akademik dürüstlük kurallarını ihlal edebilir — kendi sorumluluğunda.

---

## Mimari

```
 Ses (sistem/loopback veya mikrofon)
        │
        ▼
  VAD ile parçalama  (audio.py)   → konuşmayı sessizliğe göre cümlelere böler
        │
        ▼
  Whisper STT        (transcribe.py) → metin  → ekranda "SORU"
        │ (soru gibiyse / elle tetiklenirse)
        ▼
  LLM (Ollama/bulut) (llm.py)      → akan cevap → ekranda "CEVAP"
```

| Dosya | Görev |
|------|-------|
| `audio.py` | Ses yakalama (WASAPI loopback / mikrofon) + VAD segmentasyon |
| `transcribe.py` | faster-whisper ile konuşma→metin (GPU yoksa CPU'ya düşer) |
| `llm.py` | OpenAI-uyumlu LLM istemcisi (Ollama veya bulut) |
| `overlay.py` / `i18n.py` | Şeffaf, üstte duran modern pencere (customtkinter) + TR/EN arayüz çevirileri |
| `main.py` | Hepsini birbirine bağlayan ana program |
| `config.example.json` | Ayar şablonu (kopyala → `config.json`) |

---

## Kurulum

> Gereksinim: **Python 3.11** ([python.org](https://www.python.org/downloads/release/python-3119/) veya `winget install Python.Python.3.11`).

1. **Ayar dosyasını oluştur:** `config.example.json` dosyasını `config.json` olarak kopyala ve içine kendi API anahtarını yaz (aşağıda 3. adım). `config.json` git'e gönderilmez (`.gitignore`), anahtarın güvende kalır.
   ```
   copy config.example.json config.json
   ```

2. **Bağımlılıkları kur** (sanal ortam + paketler):
   ```
   setup.bat
   ```

3. **API anahtarını ekle** — `config.json` > `llm`. Varsayılan **Groq** (ücretsiz, hızlı, kart gerekmez):
   - [console.groq.com](https://console.groq.com) → API Keys → Create → `gsk_...` anahtarını kopyala.
   - `config.json` içindeki `"api_key": "BURAYA_..."` yerine yapıştır.

   Başka sağlayıcılar da aynı şekilde çalışır (sadece `base_url` / `model` / `api_key` değiştir):
   | Sağlayıcı | base_url | örnek model |
   |-----------|----------|-------------|
   | Groq | `https://api.groq.com/openai/v1` | `llama-3.3-70b-versatile` |
   | OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
   | Ollama (yerel) | `http://localhost:11434/v1` | `qwen2.5:7b` |
   | Gemini | `https://generativelanguage.googleapis.com/v1beta/openai/` | `gemini-2.0-flash` |

4. **(GPU – opsiyonel, önerilir)** Whisper'ı ekran kartında çalıştırmak için:
   ```
   .venv\Scripts\activate
   pip install nvidia-cublas-cu12 nvidia-cudnn-cu12 nvidia-cuda-runtime-cu12
   ```
   - Güncel NVIDIA sürücüsü gerekir (CUDA 12+). Eski sürücüde "CUDA driver version insufficient" hatası alırsın → sürücüyü güncelle.
   - DLL yolları program tarafından otomatik ayarlanır (`transcribe.py` içindeki `_add_cuda_dlls`).
   - GPU yoksa/çalışmazsa program otomatik CPU'ya düşer (config: `"device": "cpu"`, `"compute_type": "int8"`, `"model": "base"`).

---

## Çalıştırma

```
run.bat
```

İlk açılışta Whisper modeli inecek (birkaç yüz MB). Sağ üstte pencere belirir; başlık çubuğundan tutup sürükleyebilirsin.

### Kısayollar
| Tuş | İşlev |
|-----|------|
| `Ctrl+Alt+D` | **Dinle/Kayıt:** bas → soruyu dinlemeye başla, tekrar bas → cevapla |
| `Ctrl+Alt+A` | Son konuşmayı LLM'e sor (elle cevapla) |
| `Ctrl+Alt+S` | Otomatik cevabı aç/kapat |
| `Ctrl+Alt+H` | Pencereyi gizle/göster |
| `Ctrl+Alt+Q` | Çıkış |

Penceredeki **Cevapla / Dinle / Auto / X** butonları da aynı işi yapar.

### Arayüz dili (TR / EN)
Başlık çubuğunda, Dinle'nin solundaki **dil tuşu** (TR/EN rozeti) arayüzü Türkçe ↔ İngilizce çevirir — butonlar, SORU/CEVAP başlıkları, durum mesajları ve alt ipucu dahil. Rozet, *geçeceğin* dili gösterir (Türkçe arayüzdeyken "EN" yazar). Başlangıç dili `config.json` > `ui_language` (`"tr"` / `"en"`).

> Not: Dil tuşu yalnızca **arayüzü** çevirir. LLM cevapları zaten **sorunun diline** göre otomatik gelir (Türkçe soru → Türkçe cevap), arayüz dilinden bağımsız.

### "Dinle" modu (önceden bas, sonra soruyu yakala)
Hoca soru sormak üzereyken **Dinle** butonuna (veya `Ctrl+Alt+D`) bas → buton kırmızı "● Kayıt..." olur ve sistem sesini dinlemeye başlar. Soru bitince **tekrar bas** → o ana kadar duyulan tüm cümleleri tek soru olarak LLM'e gönderip cevaplar. Birden fazla cümlelik sorular için idealdir; otomatik moda göre tam kontrol sende olur.

---

## Ses kaynağı seçimi (önemli)

`config.json` > `audio` > `source`:

- `"loopback"` → **online toplantı/ders** sesi (Zoom, Meet, Teams, YouTube...). Kulaklıktan/hoparlörden gelen sesi yakalar. Bunun için kulaklık takılıyken bile çalışır.
- `"mic"` → **yüz yüze ders** (mikrofonla ortamdaki sesi yakalar).

Belirli bir cihaz seçmek istersen önce cihazları listele:
```
devices.bat
```
Sonra `config.json` > `audio` > `device` alanına cihaz adının bir kısmını yaz (örn. `"Kulaklik"`), `null` = varsayılan.

---

## İnce ayar (`config.json`)

- `whisper.model`: `tiny` / `base` / `small` / `medium` / `large-v3`. Büyük = daha doğru ama yavaş. GPU'da `small`–`medium` iyi denge.
- `whisper.language`: `null` = otomatik (TR/EN karışık için ideal), `"tr"` veya `"en"` ile sabitleyebilirsin (biraz daha hızlı/doğru).
- `audio.silence_ms`: Bir cümlenin "bitti" sayılması için gereken sessizlik (ms). Çok bölünüyorsa artır.
- `audio.vad_aggressiveness`: 0–3. Gürültülü ortamda 3 yap.
- `llm.auto_answer`: `true` ise soru gibi görünen her cümleye otomatik cevap üretir. `false` ise sadece `Ctrl+Alt+A` ile cevaplar.
- `overlay.opacity`: 0–1 saydamlık.

---

## Sık karşılaşılan sorunlar

- **"WASAPI host API bulunamadı"** → Windows dışında çalışmaz; loopback yalnız Windows.
- **Cevap yerine `[LLM hatası]`** → Ollama açık değil ya da model inmemiş (`ollama pull ...`), veya bulut API anahtarı yanlış.
- **GPU hatası / cudnn** → `pip install nvidia-cublas-cu12 nvidia-cudnn-cu12` ya da config'de `"device": "cpu"`, `"compute_type": "int8"`.
- **Kısayollar çalışmıyor** → `keyboard` kütüphanesi bazı sistemlerde yönetici hakkı ister; `run.bat`'ı yönetici olarak çalıştır.
- **Ses gelmiyor** → `devices.bat` ile doğru cihazı bul, `config.json`'a yaz; kulaklık/hoparlör gerçekten ses veriyor mu kontrol et.
```
