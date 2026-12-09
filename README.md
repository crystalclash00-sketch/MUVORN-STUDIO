# MUVORN STUDIO

**Your Personal Local-First AI Animation Production Studio.**

MUVORN STUDIO is a script-to-animation production platform built to run locally on Windows without mandatory cloud subscriptions or paid API keys. Paste or import a script, define locked Character Bibles and local voice profiles, generate lip-synced 2D animated scenes with multi-track audio and subtitles, edit on a timeline, and export MP4 videos via FFmpeg.

## Key Capabilities

- **Project & Series Isolation**: Independent project storage (`projects/<id>/`) and SQLite metadata, plus multi-episode Series continuity.
- **Character Studio & Character Bible**: Front/Side/Back/Face reference assets, custom reference uploads, consistency locking, and version history.
- **Script Understanding Engine**: Parses `.txt`, `.md`, and screenplay text into structured scene breakdowns while preserving original dialogue verbatim.
- **Local Voice Studio**: Works offline out-of-the-box with Windows SAPI5 voices + `librosa`/`scipy` emotion/pitch/speed DSP, with optional Piper ONNX and Kokoro ONNX neural voice packs.
- **Modular Animation Engine**: Built-in CPU-friendly 2D Rigged Character Animator (audio-driven lip-sync, eye blinking, emotional expressions, parallax environments, camera pans/zooms) plus modular connectors for ComfyUI and Blender.
- **Multi-Track Timeline & Export Studio**: 7-track timeline, inline subtitle editing, and FFmpeg MP4 (H.264/AAC) export in Landscape (`16:9`), Portrait (`9:16`), Square (`1:1`), or Custom dimensions.

## Quick Launch

Double-click `MUVORN-STUDIO.bat` or run:

```powershell
.\scripts\launch_studio.ps1
```

See [START_HERE.md](START_HERE.md) for a 3-minute walkthrough and [documentation/FEATURE_STATUS.md](documentation/FEATURE_STATUS.md) for an honest breakdown of tested capabilities and hardware limits.
