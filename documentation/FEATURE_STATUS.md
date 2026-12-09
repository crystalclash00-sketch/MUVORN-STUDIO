# Feature Status Matrix (Honest Capability Report)

| Feature | Status | Offline | Local Processing | Notes |
|---|---|---|---|---|
| Project & Series Management + Isolation | **Implemented & Tested** | Yes | Yes | SQLite WAL + isolated `projects/<id>/` folders |
| ZIP Project Backup | **Implemented & Tested** | Yes | Yes | Saves snapshot JSON + all assets |
| Character Bible + Lock + Version History | **Implemented & Tested** | Yes | Yes | Front/Side/Back/Face PNG generation + custom upload |
| 8 Animation Style Presets + Custom Styles | **Implemented & Tested** | Yes | Yes | Distinct palettes, lighting, and rendering themes |
| Script Analyzer (TXT/MD/Screenplay) | **Implemented & Tested** | Yes | Yes | Preserves dialogue verbatim; outputs structured plan |
| Local TTS (SAPI5 + Emotion DSP) | **Implemented & Tested** | Yes | Yes | Real WAV synthesis + librosa pitch/speed/EQ |
| Piper ONNX / Kokoro ONNX Support | **Installed (Model Optional)** | Yes | Yes | Requires downloading `.onnx` models into `models/` |
| Bangla / Banglish Voice Support | **Partial** | Yes | Yes | Phonetic transliteration + pronunciation map; native neural Bangla needs `bn_BD` Piper model |
| 2D Rigged Character Animation + Lip-Sync | **Implemented & Tested** | Yes | Yes | Audio RMS lip-sync, blinks, gestures, parallax, camera zoom |
| Multi-Track Audio Mixing & Subtitles | **Implemented & Tested** | Yes | Yes | Procedural BGM/SFX + FFmpeg `amix`/`loudnorm` + SRT |
| Multi-Track Timeline Editor & Export | **Implemented & Tested** | Yes | Yes | 7 tracks, subtitle edit, MP4 H.264/AAC (16:9, 9:16, 1:1) |
| Background Render Queue & Cancel | **Implemented & Tested** | Yes | Yes | Preserves completed scenes on cancel/failure |
| Desktop Launcher (`MUVORN-STUDIO.bat` + Electron) | **Implemented** | Yes | Yes | Electron wrapper requires `cd desktop && npm install`; Edge `--app` works immediately |
| ComfyUI / AnimateDiff / Blender 3D | **Optional / Guarded** | Yes | Yes | Disabled/guarded on 7.3 GB RAM / 512 MB Radeon Vega iGPU |
