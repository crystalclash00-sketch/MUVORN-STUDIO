"""Scene Studio routes: CRUD, duplication, reordering, single-scene generation, and batch generation."""

from __future__ import annotations

import json
import threading
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.database import db_session, new_id, utc_now
from backend.jobs import job_manager
from engine.scene_generator.generator import generate_single_scene

router = APIRouter(prefix="/api", tags=["scenes"])


class SceneCreate(BaseModel):
    episode_id: str | None = None
    title: str = "New Scene"
    location: str = "Town Square"
    environment_description: str = ""
    characters: list[str] = Field(default_factory=list)
    actions: str = ""
    dialogue: list[dict[str, Any]] = Field(default_factory=list)
    narration: str = ""
    duration: float = 5.0
    camera_settings: dict[str, Any] = Field(default_factory=dict)
    audio_settings: dict[str, Any] = Field(default_factory=dict)
    transition_settings: dict[str, Any] = Field(default_factory=lambda: {"type": "cut", "duration": 0.4})


class SceneUpdate(BaseModel):
    title: str | None = None
    location: str | None = None
    environment_description: str | None = None
    background_asset: str | None = None
    characters: list[str] | None = None
    actions: str | None = None
    dialogue: list[dict[str, Any]] | None = None
    narration: str | None = None
    duration: float | None = None
    camera_settings: dict[str, Any] | None = None
    animation_settings: dict[str, Any] | None = None
    audio_settings: dict[str, Any] | None = None
    transition_settings: dict[str, Any] | None = None


class ReorderRequest(BaseModel):
    scene_ids: list[str]


def _row_to_scene(row: Any) -> dict[str, Any]:
    d = dict(row)
    d["characters"] = json.loads(d.pop("characters_json") or "[]")
    d["dialogue"] = json.loads(d.pop("dialogue_json") or "[]")
    d["camera_settings"] = json.loads(d.pop("camera_settings_json") or "{}")
    d["animation_settings"] = json.loads(d.pop("animation_settings_json") or "{}")
    d["audio_settings"] = json.loads(d.pop("audio_settings_json") or "{}")
    d["transition_settings"] = json.loads(d.pop("transition_settings_json") or "{}")
    pid = d["project_id"]
    if d.get("preview_video_path"):
        d["preview_video_url"] = f"/media/projects/{pid}/{d['preview_video_path']}"
    else:
        d["preview_video_url"] = None
    if d.get("audio_mix_path"):
        d["audio_mix_url"] = f"/media/projects/{pid}/{d['audio_mix_path']}"
    else:
        d["audio_mix_url"] = None
    return d


@router.get("/projects/{project_id}/scenes")
def list_scenes(project_id: str, episode_id: str | None = None) -> list[dict[str, Any]]:
    with db_session() as conn:
        if episode_id:
            rows = conn.execute(
                "SELECT * FROM scenes WHERE project_id = ? AND episode_id = ? ORDER BY scene_number ASC",
                (project_id, episode_id),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM scenes WHERE project_id = ? ORDER BY scene_number ASC",
                (project_id,),
            ).fetchall()
        return [_row_to_scene(r) for r in rows]


@router.post("/projects/{project_id}/scenes")
def create_scene(project_id: str, payload: SceneCreate) -> dict[str, Any]:
    now = utc_now()
    sc_id = new_id("scn")
    with db_session() as conn:
        proj = conn.execute("SELECT project_id FROM projects WHERE project_id = ?", (project_id,)).fetchone()
        if not proj:
            raise HTTPException(status_code=404, detail="Project not found")
        ep_id = payload.episode_id
        if not ep_id:
            ep = conn.execute("SELECT episode_id FROM episodes WHERE project_id = ? ORDER BY episode_number ASC LIMIT 1", (project_id,)).fetchone()
            ep_id = ep["episode_id"] if ep else None

        max_num = conn.execute(
            "SELECT COALESCE(MAX(scene_number), 0) FROM scenes WHERE project_id = ? AND (? IS NULL OR episode_id = ?)",
            (project_id, ep_id, ep_id),
        ).fetchone()[0]

        conn.execute(
            """
            INSERT INTO scenes (
                scene_id, project_id, episode_id, scene_number, title, location,
                environment_description, characters_json, actions, dialogue_json,
                narration, camera_settings_json, duration, animation_settings_json,
                audio_settings_json, transition_settings_json, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '{}', ?, ?, 'planned', ?, ?)
            """,
            (
                sc_id, project_id, ep_id, int(max_num) + 1, payload.title, payload.location,
                payload.environment_description, json.dumps(payload.characters), payload.actions,
                json.dumps(payload.dialogue), payload.narration, json.dumps(payload.camera_settings),
                payload.duration, json.dumps(payload.audio_settings), json.dumps(payload.transition_settings),
                now, now,
            ),
        )
        return _row_to_scene(conn.execute("SELECT * FROM scenes WHERE scene_id = ?", (sc_id,)).fetchone())


@router.patch("/scenes/{scene_id}")
def update_scene(scene_id: str, payload: SceneUpdate) -> dict[str, Any]:
    raw = payload.model_dump(exclude_unset=True)
    json_map = {
        "characters": "characters_json",
        "dialogue": "dialogue_json",
        "camera_settings": "camera_settings_json",
        "animation_settings": "animation_settings_json",
        "audio_settings": "audio_settings_json",
        "transition_settings": "transition_settings_json",
    }
    updates: dict[str, Any] = {}
    for k, v in raw.items():
        if k in json_map:
            updates[json_map[k]] = json.dumps(v)
        else:
            updates[k] = v
    if not updates:
        with db_session() as conn:
            row = conn.execute("SELECT * FROM scenes WHERE scene_id = ?", (scene_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Scene not found")
            return _row_to_scene(row)

    updates["updated_at"] = utc_now()
    cols = ", ".join(f"{k} = ?" for k in updates)
    with db_session() as conn:
        res = conn.execute(f"UPDATE scenes SET {cols} WHERE scene_id = ?", list(updates.values()) + [scene_id])
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Scene not found")
        return _row_to_scene(conn.execute("SELECT * FROM scenes WHERE scene_id = ?", (scene_id,)).fetchone())


@router.post("/scenes/{scene_id}/duplicate")
def duplicate_scene(scene_id: str) -> dict[str, Any]:
    now = utc_now()
    with db_session() as conn:
        row = conn.execute("SELECT * FROM scenes WHERE scene_id = ?", (scene_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Scene not found")
        src = dict(row)
        new_sc_id = new_id("scn")
        max_num = conn.execute(
            "SELECT COALESCE(MAX(scene_number), 0) FROM scenes WHERE project_id = ?",
            (src["project_id"],),
        ).fetchone()[0]
        conn.execute(
            """
            INSERT INTO scenes (
                scene_id, project_id, episode_id, script_id, scene_number, title, location,
                environment_description, background_asset, characters_json, actions,
                dialogue_json, narration, camera_settings_json, duration,
                animation_settings_json, audio_settings_json, transition_settings_json,
                status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'planned', ?, ?)
            """,
            (
                new_sc_id, src["project_id"], src["episode_id"], src["script_id"],
                int(max_num) + 1, f"{src['title']} (Copy)", src["location"],
                src["environment_description"], src["background_asset"], src["characters_json"],
                src["actions"], src["dialogue_json"], src["narration"],
                src["camera_settings_json"], src["duration"], src["animation_settings_json"],
                src["audio_settings_json"], src["transition_settings_json"], now, now,
            ),
        )
        return _row_to_scene(conn.execute("SELECT * FROM scenes WHERE scene_id = ?", (new_sc_id,)).fetchone())


@router.post("/projects/{project_id}/scenes/reorder")
def reorder_scenes(project_id: str, payload: ReorderRequest) -> list[dict[str, Any]]:
    now = utc_now()
    with db_session() as conn:
        for idx, sid in enumerate(payload.scene_ids, start=1):
            conn.execute(
                "UPDATE scenes SET scene_number = ?, updated_at = ? WHERE scene_id = ? AND project_id = ?",
                (idx, now, sid, project_id),
            )
    return list_scenes(project_id)


@router.delete("/scenes/{scene_id}")
def delete_scene(scene_id: str) -> dict[str, str]:
    with db_session() as conn:
        res = conn.execute("DELETE FROM scenes WHERE scene_id = ?", (scene_id,))
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Scene not found")
    return {"deleted": scene_id}


@router.post("/scenes/{scene_id}/generate")
def generate_scene_endpoint(scene_id: str, sync: bool = False) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT project_id, episode_id, scene_number FROM scenes WHERE scene_id = ?", (scene_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Scene not found")
        project_id = row["project_id"]
        episode_id = row["episode_id"]

    if sync:
        updated = generate_single_scene(scene_id)
        return {"mode": "sync", "scene": _row_to_scene(updated)}

    def _worker(job_id: str, cancel_ev: threading.Event) -> str:
        res = generate_single_scene(
            scene_id,
            cancel_event=cancel_ev,
            progress_cb=lambda pct, msg: job_manager.update_job(job_id, progress=pct, message=msg),
        )
        return res.get("preview_video_path") or ""

    job = job_manager.submit_job(
        project_id=project_id,
        episode_id=episode_id,
        job_type="scene_generation",
        params={"scene_id": scene_id},
        worker=_worker,
    )
    return {"mode": "async", "job": job}


@router.post("/projects/{project_id}/generate-all")
def generate_all_scenes(project_id: str, episode_id: str | None = None) -> dict[str, Any]:
    with db_session() as conn:
        if episode_id:
            rows = conn.execute(
                "SELECT scene_id, scene_number FROM scenes WHERE project_id = ? AND episode_id = ? ORDER BY scene_number ASC",
                (project_id, episode_id),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT scene_id, scene_number FROM scenes WHERE project_id = ? ORDER BY scene_number ASC",
                (project_id,),
            ).fetchall()
        scene_ids = [r["scene_id"] for r in rows]

    if not scene_ids:
        raise HTTPException(status_code=400, detail="No scenes found to generate")

    def _worker(job_id: str, cancel_ev: threading.Event) -> str:
        total = len(scene_ids)
        for idx, sid in enumerate(scene_ids):
            if cancel_ev.is_set():
                raise RuntimeError("Batch generation cancelled")
            base = (idx / total) * 100.0
            span = 100.0 / total
            generate_single_scene(
                sid,
                cancel_event=cancel_ev,
                progress_cb=lambda pct, msg, b=base, s=span: job_manager.update_job(
                    job_id,
                    progress=b + (pct / 100.0) * s,
                    message=f"[{idx + 1}/{total}] {msg}",
                ),
            )
        return f"Generated {total} scenes"

    job = job_manager.submit_job(
        project_id=project_id,
        episode_id=episode_id,
        job_type="batch_scene_generation",
        params={"scene_ids": scene_ids},
        worker=_worker,
    )
    return {"job": job}
