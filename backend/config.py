"""Core path and runtime configuration for MUVORN STUDIO."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
ENGINE_DIR = ROOT_DIR / "engine"
FRONTEND_DIR = ROOT_DIR / "frontend"
FRONTEND_DIST_DIR = FRONTEND_DIR / "dist"
PROJECTS_DIR = Path(os.environ.get("MUVORN_PROJECTS_DIR", str(ROOT_DIR / "projects")))
ASSETS_DIR = Path(os.environ.get("MUVORN_ASSETS_DIR", str(ROOT_DIR / "assets")))
MODELS_DIR = Path(os.environ.get("MUVORN_MODELS_DIR", str(ROOT_DIR / "models")))
TEMPLATES_DIR = ROOT_DIR / "templates"
DB_PATH = Path(os.environ.get("MUVORN_DB_PATH", str(ROOT_DIR / "muvorn_studio.db")))

for _d in (PROJECTS_DIR, ASSETS_DIR, ASSETS_DIR / "bgm", ASSETS_DIR / "sfx", MODELS_DIR, MODELS_DIR / "piper", MODELS_DIR / "kokoro", MODELS_DIR / "whisper"):
    _d.mkdir(parents=True, exist_ok=True)


def find_executable(name: str, extra_candidates: list[str] | None = None) -> str | None:
    """Locate a binary on PATH or common Windows install paths."""
    found = shutil.which(name)
    if found:
        return found
    for candidate in extra_candidates or []:
        if Path(candidate).exists():
            return candidate
    return None


FFMPEG_BIN = os.environ.get("MUVORN_FFMPEG_BIN") or find_executable(
    "ffmpeg",
    [
        r"D:\ffmpeg-master-latest-win64-gpl\ffmpeg-master-latest-win64-gpl\bin\ffmpeg.exe",
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
    ],
)

FFPROBE_BIN = os.environ.get("MUVORN_FFPROBE_BIN") or find_executable(
    "ffprobe",
    [
        r"D:\ffmpeg-master-latest-win64-gpl\ffmpeg-master-latest-win64-gpl\bin\ffprobe.exe",
        r"C:\ffmpeg\bin\ffprobe.exe",
        r"C:\Program Files\ffmpeg\bin\ffprobe.exe",
    ],
)

DEFAULT_PORT = int(os.environ.get("MUVORN_PORT", "8765"))
DEFAULT_HOST = os.environ.get("MUVORN_HOST", "127.0.0.1")


def get_project_dir(project_id: str) -> Path:
    """Return and ensure the isolated storage directory for a project."""
    p = PROJECTS_DIR / project_id
    for sub in ("characters", "scripts", "scenes", "audio", "renders", "assets", "backups"):
        (p / sub).mkdir(parents=True, exist_ok=True)
    return p
