"""Script Studio routes: import TXT/MD, versioning, script analysis, and scene breakdown approval."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from backend.database import db_session, new_id, utc_now
from engine.script_analyzer.analyzer import analyze_script

router = APIRouter(prefix="/api", tags=["scripts"])


class ScriptCreate(BaseModel):
    episode_id: str | None = None
    title: str = Field(..., min_length=1, max_length=120)
    content: str = Field(..., min_length=1)


class ApproveBreakdownRequest(BaseModel):
    episode_id: str | None = None
    scenes: list[dict[str, Any]] | None = None
    replace_existing: bool = True


def _row_to_script(row: Any) -> dict[str, Any]:
    d = dict(row)
    d["analysis"] = json.loads(d.pop("analysis_json") or "{}")
    return d


@router.get("/projects/{project_id}/scripts")
def list_scripts(project_id: str, episode_id: str | None = None) -> list[dict[str, Any]]:
    with db_session() as conn:
        if episode_id:
            rows = conn.execute(
                "SELECT * FROM scripts WHERE project_id = ? AND episode_id = ? ORDER BY version DESC, created_at DESC",
                (project_id, episode_id),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM scripts WHERE project_id = ? ORDER BY created_at DESC",
                (project_id,),
            ).fetchall()
        return [_row_to_script(r) for r in rows]


@router.post("/projects/{project_id}/scripts")
def save_script(project_id: str, payload: ScriptCreate) -> dict[str, Any]:
    now = utc_now()
    sid = new_id("scr")
    with db_session() as conn:
        proj = conn.execute("SELECT project_id FROM projects WHERE project_id = ?", (project_id,)).fetchone()
        if not proj:
            raise HTTPException(status_code=404, detail="Project not found")
        ep_id = payload.episode_id
        if not ep_id:
            ep = conn.execute(
                "SELECT episode_id FROM episodes WHERE project_id = ? ORDER BY episode_number ASC LIMIT 1",
                (project_id,),
            ).fetchone()
            ep_id = ep["episode_id"] if ep else None

        ver_row = conn.execute(
            "SELECT COALESCE(MAX(version), 0) FROM scripts WHERE project_id = ? AND title = ?",
            (project_id, payload.title.strip()),
        ).fetchone()
        version = int(ver_row[0]) + 1

        conn.execute(
            """
            INSERT INTO scripts (script_id, project_id, episode_id, title, content, version, analysis_json, is_approved, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, '{}', 0, ?, ?)
            """,
            (sid, project_id, ep_id, payload.title.strip(), payload.content, version, now, now),
        )
        return _row_to_script(conn.execute("SELECT * FROM scripts WHERE script_id = ?", (sid,)).fetchone())


@router.post("/projects/{project_id}/scripts/upload")
async def upload_script_file(
    project_id: str,
    episode_id: str | None = Form(None),
    title: str | None = Form(None),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    raw_bytes = await file.read()
    text = raw_bytes.decode("utf-8", errors="replace")
    resolved_title = (title or file.filename or "Imported Script").rsplit(".", 1)[0]
    return save_script(project_id, ScriptCreate(episode_id=episode_id, title=resolved_title, content=text))


@router.post("/scripts/{script_id}/analyze")
def run_script_analysis(script_id: str) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM scripts WHERE script_id = ?", (script_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Script not found")
        script = dict(row)
        chars = [
            r["name"]
            for r in conn.execute("SELECT name FROM characters WHERE project_id = ?", (script["project_id"],)).fetchall()
        ]

    analysis = analyze_script(script["content"], known_characters=chars)
    with db_session() as conn:
        conn.execute(
            "UPDATE scripts SET analysis_json = ?, updated_at = ? WHERE script_id = ?",
            (json.dumps(analysis), utc_now(), script_id),
        )
        return _row_to_script(conn.execute("SELECT * FROM scripts WHERE script_id = ?", (script_id,)).fetchone())


@router.post("/scripts/{script_id}/approve-scenes")
def approve_script_scenes(script_id: str, payload: ApproveBreakdownRequest) -> dict[str, Any]:
    now = utc_now()
    with db_session() as conn:
        row = conn.execute("SELECT * FROM scripts WHERE script_id = ?", (script_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Script not found")
        script = dict(row)
        project_id = script["project_id"]
        episode_id = payload.episode_id or script.get("episode_id")

        analysis = json.loads(script.get("analysis_json") or "{}")
        scenes_plan = payload.scenes if payload.scenes is not None else analysis.get("scenes", [])
        if not scenes_plan:
            analysis = analyze_script(script["content"])
            scenes_plan = analysis.get("scenes", [])

        if payload.replace_existing:
            if episode_id:
                conn.execute("DELETE FROM scenes WHERE project_id = ? AND episode_id = ?", (project_id, episode_id))
            else:
                conn.execute("DELETE FROM scenes WHERE project_id = ?", (project_id,))

        created_scenes: list[dict[str, Any]] = []
        for idx, sc in enumerate(scenes_plan, start=1):
            sc_id = new_id("scn")
            conn.execute(
                """
                INSERT INTO scenes (
                    scene_id, project_id, episode_id, script_id, scene_number, title,
                    location, environment_description, characters_json, actions,
                    dialogue_json, narration, camera_settings_json, duration,
                    animation_settings_json, audio_settings_json, transition_settings_json,
                    status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '{}', ?, ?, 'planned', ?, ?)
                """,
                (
                    sc_id,
                    project_id,
                    episode_id,
                    script_id,
                    int(sc.get("scene_number") or idx),
                    sc.get("title") or f"Scene {idx:02d}",
                    sc.get("location") or "",
                    sc.get("environment_description") or "",
                    json.dumps(sc.get("characters") or []),
                    sc.get("actions") or "",
                    json.dumps(sc.get("dialogue") or []),
                    sc.get("narration") or "",
                    json.dumps(sc.get("camera_settings") or {}),
                    float(sc.get("duration") or 5.0),
                    json.dumps(sc.get("audio_settings") or {}),
                    json.dumps(sc.get("transition_settings") or {"type": "cut", "duration": 0.4}),
                    now,
                    now,
                ),
            )
            created_scenes.append(dict(conn.execute("SELECT * FROM scenes WHERE scene_id = ?", (sc_id,)).fetchone()))

        conn.execute("UPDATE scripts SET is_approved = 1, updated_at = ? WHERE script_id = ?", (now, script_id))
        return {"approved": True, "scene_count": len(created_scenes), "scenes": created_scenes}
