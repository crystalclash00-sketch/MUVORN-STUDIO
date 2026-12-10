"""GitHub Profile Studio API routes (local generation, preview, and ZIP download only — never publishes or pushes)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from backend.config import ASSETS_DIR
from backend.database import db_session, new_id, utc_now
from engine.github_profile_engine.exporter import generate_local_profile_bundle

router = APIRouter(prefix="/api/github-profile", tags=["github-profile"])


def ensure_github_profiles_table() -> None:
    with db_session() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS github_profiles (
                bundle_id TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                display_name TEXT NOT NULL,
                theme_color TEXT NOT NULL,
                config_json TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


def _private_photo_dir(bundle_id: str) -> Path:
    # Stored strictly outside the export bundle so raw photos are never bundled or published
    d = ASSETS_DIR / "_local_private_portraits" / bundle_id
    d.mkdir(parents=True, exist_ok=True)
    return d


@router.get("/history")
def list_generated_profiles() -> list[dict[str, Any]]:
    ensure_github_profiles_table()
    with db_session() as conn:
        rows = conn.execute(
            "SELECT bundle_id, username, display_name, theme_color, created_at FROM github_profiles ORDER BY created_at DESC LIMIT 20"
        ).fetchall()
        return [dict(r) for r in rows]


@router.get("/{bundle_id}")
def get_generated_profile(bundle_id: str) -> dict[str, Any]:
    ensure_github_profiles_table()
    with db_session() as conn:
        row = conn.execute("SELECT result_json FROM github_profiles WHERE bundle_id = ?", (bundle_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Generated GitHub profile bundle not found")
        return json.loads(row["result_json"])


@router.post("/generate")
async def generate_github_profile(
    username: str = Form(...),
    display_name: str = Form(""),
    role: str = Form("AI & Software Builder"),
    extra_line: str = Form(""),
    tagline: str = Form(""),
    phrases_json: str = Form("[]"),
    theme_color: str = Form("lavender"),
    links_json: str = Form("[]"),
    enable_daily_action: bool = Form(True),
    photo: UploadFile | None = File(None),
    reuse_bundle_id: str | None = Form(None),
) -> dict[str, Any]:
    ensure_github_profiles_table()
    bundle_id = new_id("ghp")

    try:
        phrases = json.loads(phrases_json) if phrases_json else []
    except Exception:
        phrases = [p.strip() for p in phrases_json.split("|") if p.strip()]

    try:
        links = json.loads(links_json) if links_json else []
    except Exception:
        links = []

    photo_path: Path | None = None
    if photo is not None and photo.filename:
        pdir = _private_photo_dir(bundle_id)
        ext = Path(photo.filename).suffix or ".jpg"
        photo_path = pdir / f"source_portrait{ext}"
        with photo_path.open("wb") as out:
            shutil.copyfileobj(photo.file, out)
    elif reuse_bundle_id:
        prev_dir = ASSETS_DIR / "_local_private_portraits" / reuse_bundle_id
        if prev_dir.exists():
            found = list(prev_dir.glob("source_portrait*"))
            if found:
                # Copy private reference locally for regeneration; never added to export ZIP
                pdir = _private_photo_dir(bundle_id)
                photo_path = pdir / found[0].name
                shutil.copy2(found[0], photo_path)

    try:
        result = generate_local_profile_bundle(
            bundle_id=bundle_id,
            username=username,
            display_name=display_name or username,
            role=role,
            extra_line=extra_line,
            tagline=tagline,
            phrases=phrases if isinstance(phrases, list) else [],
            theme_color=theme_color,
            links=links if isinstance(links, list) else [],
            photo_path=photo_path,
            enable_daily_action=enable_daily_action,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO github_profiles (bundle_id, username, display_name, theme_color, config_json, result_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                bundle_id,
                result["config"]["username"],
                result["config"]["display_name"],
                result["config"]["theme_hex"],
                json.dumps(result["config"]),
                json.dumps(result),
                utc_now(),
            ),
        )

    return result


@router.get("/{bundle_id}/download")
def download_profile_zip(bundle_id: str) -> FileResponse:
    ensure_github_profiles_table()
    with db_session() as conn:
        row = conn.execute("SELECT result_json FROM github_profiles WHERE bundle_id = ?", (bundle_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Profile bundle not found")
        data = json.loads(row["result_json"])

    zip_path = Path(data["zip_path"])
    if not zip_path.exists():
        raise HTTPException(status_code=404, detail="Bundle ZIP file missing")
    return FileResponse(str(zip_path), filename=zip_path.name, media_type="application/zip")
