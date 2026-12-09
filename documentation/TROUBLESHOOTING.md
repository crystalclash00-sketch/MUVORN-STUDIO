# Troubleshooting

- **FFmpeg not found**: Ensure `ffmpeg.exe` and `ffprobe.exe` are on `PATH` or set `MUVORN_FFMPEG_BIN` / `MUVORN_FFPROBE_BIN`. Default auto-detection checks `D:\ffmpeg-master-latest-win64-gpl\ffmpeg-master-latest-win64-gpl\bin\`.
- **Character edit blocked with 409 error**: The character is approved and locked to prevent accidental drift. Click **Approve Intentional New Version** or toggle **Locked** -> **Unlocked** in Character Studio.
- **Piper / Kokoro falling back to Windows SAPI5**: Download `.onnx` voice models into `models/piper/` or `models/kokoro/` using `scripts/download_models.py` while online; afterwards they work 100% offline.
- **Slow 4K export on 8 GB RAM / CPU**: Use `720p` or `1080p` at `24 FPS` for fast CPU rendering on Ryzen 5 5600G systems.
- **Port 8765 already in use**: Launch via `MUVORN-STUDIO.bat` or `desktop/main.js`, which automatically finds a free local port, or set `MUVORN_PORT=8770`.
