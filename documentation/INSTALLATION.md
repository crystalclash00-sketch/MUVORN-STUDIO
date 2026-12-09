# Installation Guide

## Prerequisites

- **OS**: Windows 10 / 11 (64-bit)
- **Python**: 3.11 or 3.12 (`python` on PATH)
- **Node.js**: 20+ (`node` and `npm` on PATH)
- **FFmpeg & FFprobe**: Installed on PATH or in `D:\ffmpeg-master-latest-win64-gpl\...\bin`

## Automated Setup

```powershell
cd C:\Users\User\.gemini\antigravity\scratch\MUVORN-STUDIO
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

cd frontend
npm install
npm run build
```

## Optional Desktop Electron Wrapper

To use Electron instead of the built-in Edge `--app` desktop window:

```powershell
cd desktop
npm install
```

## Optional Offline Neural TTS Models (Outside Git)

Download Piper ONNX voices into `models/piper/` using:

```powershell
.\.venv\Scripts\python.exe scripts\download_models.py --piper en_US-lessac-medium
```
