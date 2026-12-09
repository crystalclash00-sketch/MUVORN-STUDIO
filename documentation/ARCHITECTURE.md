# Architecture

MUVORN STUDIO separates UI, orchestration, persistence, and modular media engines:

```
MUVORN-STUDIO/
├── frontend/                  # React + TypeScript + Tailwind (Dark Obsidian UI)
├── backend/                   # FastAPI REST API, SQLite WAL DB, Background JobManager
├── engine/
│   ├── hardware_detector/     # CPU, RAM, AMD GPU, FFmpeg, ONNX provider inspection
│   ├── script_analyzer/       # Script parser -> structured scenes (preserves dialogue)
│   ├── character_manager/     # Character Bible locking, versioning, procedural turnarounds
│   ├── voice_engine/          # Piper ONNX, Kokoro ONNX, Windows SAPI5 + emotion DSP
│   ├── animation_engine/      # Modular registry, 2D Rig Animator, Scene Compositor, ComfyUI adapter
│   ├── audio_engine/          # Procedural BGM/SFX, FFmpeg multi-track mixer, loudnorm, SRT
│   ├── scene_generator/       # Per-scene TTS -> audio mix -> animated video -> mux pipeline
│   └── render_engine/         # FFmpeg final assembly, scaling, FPS, burn-in subtitles, cancel
├── desktop/                   # Electron desktop shell spawning backend on free port
├── projects/                  # Strictly isolated per-project folders & media
├── models/                    # Reusable local models (kept outside Git)
├── templates/                 # Sample scripts
└── tests/                     # End-to-end automated verification suite
```

## Data Isolation & Continuity

- **Database**: SQLite (`muvorn_studio.db`) with `PRAGMA foreign_keys = ON` and `WAL` journaling.
- **Project Isolation**: Every `characters`, `voice_profiles`, `scripts`, `scenes`, and `assets` row is scoped by `project_id`, and all media files live under `projects/<project_id>/`.
- **Series Continuity**: A Series links multiple `episodes` inside a single Series Project so Episode 01, Episode 02, etc. share the exact same approved Character Bibles and Voice Profiles.
