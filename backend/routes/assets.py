"""Asset Library routes: shared local BGM/SFX/models and isolated project assets."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from backend.config import ASSETS_DIR, MODELS_DIR, get_project_dir
from backend.database import db_session, new_id, utc_now
from engine.audio_engine.audio_pipeline import ensure_builtin_bgm, ensure_builtin_sfx

router = APIRouter(prefix="/api", tags=["assets"])


@router.get("/assets")
def list_assets(project_id: str | None = None) -> dict[str, Any]:
    # Ensure built-in procedural BGM & SFX exist
    builtin_bgm = []
    for mood in ("mysterious", "warm", "tense", "upbeat", "calm", "epic"):
        p = ensure_builtin_bgm(mood)
        builtin_bgm.append({"name": p.stem, "mood": mood, "url": f"/media/assets/bgm/{p.name}", "path": str(p)})

    builtin_sfx = []
    for sfx_name in ("chime", "whoosh"):
        p = ensure_builtin_sfx(sfx_name)
        builtin_sfx.append({"name": p.stem, "url": f"/media/assets/sfx/{p.name}", "path": str(p)})

    project_assets: list[dict[str, Any]] = []
    if project_id:
        with db_session() as conn:
            rows = conn.execute(
                "SELECT * FROM assets WHERE project_id = ? ORDER BY created_at DESC",
                (project_id,),
            ).fetchall()
            for r in rows:
                d = dict(r)
                d["metadata"] = json.loads(d.pop("metadata_json") or "{}")
                d["url"] = f"/media/projects/{project_id}/{d['file_path']}"
                project_assets.append(d)

    models = {
        "piper": [p.name for p in (MODELS_DIR / "piper").glob("*.onnx")],
        "kokoro": [p.name for p in (MODELS_DIR / "kokoro").glob("*.onnx")],
        "whisper": [p.name for p in (MODELS_DIR / "whisper").glob("*")],
    }

    return {
        "builtin_bgm": builtin_bgm,
        "builtin_sfx": builtin_sfx,
        "project_assets": project_assets,
        "shared_models": models,
    }


@router.post("/projects/{project_id}/assets/upload")
async def upload_project_asset(
    project_id: str,
    asset_type: str = Form("background"),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    with db_session() as conn:
        proj = conn.execute("SELECT project_id FROM projects WHERE project_id = ?", (project_id,)).fetchone()
        if not proj:
            raise HTTPException(status_code=404, detail="Project not found")

    proj_dir = get_project_dir(project_id)
    assets_sub = proj_dir / "assets"
    assets_sub.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename or f"asset_{new_id()}").name
    dest = assets_sub / f"{new_id('ast')}_{safe_name}"
    with dest.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    rel = dest.relative_to(proj_dir).as_posix()
    aid = new_id("ast")
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO assets (asset_id, project_id, asset_type, name, file_path, metadata_json, is_shared, created_at)
            VALUES (?, ?, ?, ?, ?, '{}', 0, ?)
            """,
            (aid, project_id, asset_type, safe_name, rel, utc_now()),
        )
        row = dict(conn.execute("SELECT * FROM assets WHERE asset_id = ?", (aid,)).fetchone())
    row["url"] = f"/media/projects/{project_id}/{rel}"
    return row
