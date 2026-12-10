"""Main FastAPI entry point for MUVORN STUDIO."""

from __future__ import annotations

from pathlib import Path
import os

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import ASSETS_DIR, DEFAULT_HOST, DEFAULT_PORT, FRONTEND_DIST_DIR, PROJECTS_DIR
from backend.database import init_db
from backend.routes import assets, characters, github_profile, projects, render, scenes, scripts, styles, system, timeline, voices

init_db()

app = FastAPI(
    title="MUVORN STUDIO",
    description="Your Personal Local-First AI Animation Production Studio",
    version="1.0.0",
)

_default_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "https://frontend-chi-seven-57.vercel.app",
    "https://frontend-git-feature-voicestudio-character-refresh-km-official1.vercel.app",
]
_allowed_origins = [
    origin.strip()
    for origin in os.environ.get("MUVORN_ALLOWED_ORIGINS", ",".join(_default_origins)).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router_mod in (system, projects, styles, characters, voices, scripts, scenes, timeline, render, assets, github_profile):
    app.include_router(router_mod.router)

# Serve isolated project media and shared audio assets safely
app.mount("/media/projects", StaticFiles(directory=str(PROJECTS_DIR)), name="media_projects")
app.mount("/media/assets", StaticFiles(directory=str(ASSETS_DIR)), name="media_assets")

if FRONTEND_DIST_DIR.exists():
    assets_static = FRONTEND_DIST_DIR / "assets"
    if assets_static.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_static)), name="frontend_assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str) -> FileResponse:
        candidate = FRONTEND_DIST_DIR / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))


def main() -> None:
    uvicorn.run("backend.main:app", host=DEFAULT_HOST, port=DEFAULT_PORT, log_level="info")


if __name__ == "__main__":
    main()
