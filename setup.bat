@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Sanal ortam olusturuluyor (.venv) ===
py -3.11 -m venv .venv
call .venv\Scripts\activate.bat
echo === pip guncelleniyor ===
python -m pip install --upgrade pip
echo === Bagimliliklar kuruluyor ===
pip install -r requirements.txt
echo.
echo === (Opsiyonel) Whisper'i GPU'da (NVIDIA) calistirmak icin: ===
echo     pip install nvidia-cublas-cu12 nvidia-cudnn-cu12 nvidia-cuda-runtime-cu12
echo     (DLL yollari otomatik ayarlanir; ayrica guncel NVIDIA surucusu - CUDA 12+ gerekir)
echo.
echo Kurulum bitti. Calistirmak icin: run.bat
pause
