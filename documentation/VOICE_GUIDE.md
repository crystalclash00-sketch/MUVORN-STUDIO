# Voice Studio Guide

## Available Local TTS Engines

1. **Windows SAPI5 (`sapi5`) — Ready Offline Out-of-the-Box**:
   - Uses locally installed Windows speech voices (`Microsoft David Desktop`, `Microsoft Zira Desktop`, plus any Windows language packs installed).
   - Combined with MUVORN's `librosa`/`scipy` Emotion DSP for distinct character pitch, speed, and emotional delivery (`happy`, `sad`, `excited`, `calm`, `serious`, `angry`, `mysterious`, `narration`).
2. **Piper Neural TTS (`piper`, MIT License)**:
   - Python package (`piper-tts`) is installed in `.venv`.
   - Place any `.onnx` + `.onnx.json` voice model in `models/piper/` (or run `scripts/download_models.py --piper en_US-lessac-medium`).
3. **Kokoro-82M ONNX (`kokoro`, Apache-2.0 License)**:
   - Python package (`kokoro-onnx`) is installed in `.venv`.
   - Place `kokoro-v1.0.onnx` and `voices-v1.0.bin` in `models/kokoro/`.

## Bangla & Banglish Support

- **Banglish**: Handled directly using custom pronunciation overrides (e.g., `Amar=Ah-mar`) and selected TTS voice.
- **Bangla Script (`\u0980-\u09FF`)**: If a native `bn_BD` Piper model is placed in `models/piper/`, Piper speaks Bangla directly. When falling back to English SAPI5 voices, MUVORN transliterates Bengali script phonetically and clearly notes the limitation in the UI.
