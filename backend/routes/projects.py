"""Project, Series, Episode, and Backup management with strict per-project isolation."""

from __future__ import annotations

import json
import shutil
import zipfile
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.config import PROJECTS_DIR, get_project_dir
from backend.database import db_session, new_id, utc_now

router = APIRouter(prefix="/api", tags=["projects"])


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: str = ""
    project_type: str = "Short Animation"
    animation_style_id: str = "style_3d_cartoon"
    orientation: str = "LANDSCAPE"
    width: int = 1920
    height: int = 1080
    fps: int = 24
    default_language: str = "English"
    series_id: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    project_type: str | None = None
    animation_style_id: str | None = None
    orientation: str | None = None
    width: int | None = None
    height: int | None = None
    fps: int | None = None
    default_language: str | None = None


class SeriesCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    description: str = ""
    world_settings: str = ""
    locations: list[str] = Field(default_factory=list)
    default_style_id: str = "style_3d_cartoon"
    orientation: str = "LANDSCAPE"
    width: int = 1920
    height: int = 1080
    fps: int = 24
    default_language: str = "English"


class EpisodeCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    episode_number: int | None = None
    synopsis: str = ""


class EpisodeUpdate(BaseModel):
    title: str | None = None
    episode_number: int | None = None
    synopsis: str | None = None
    status: str | None = None


@router.get("/projects")
def list_projects() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT p.*,
                (SELECT COUNT(*) FROM characters c WHERE c.project_id = p.project_id) AS character_count,
                (SELECT COUNT(*) FROM scenes s WHERE s.project_id = p.project_id) AS scene_count,
                (SELECT COUNT(*) FROM episodes e WHERE e.project_id = p.project_id) AS episode_count
            FROM projects p
            ORDER BY p.updated_at DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]


@router.post("/projects")
def create_project(payload: ProjectCreate) -> dict[str, Any]:
    pid = new_id("proj")
    now = utc_now()
    w = max(320, payload.width)
    h = max(320, payload.height)
    w = w if w % 2 == 0 else w + 1
    h = h if h % 2 == 0 else h + 1

    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO projects (
                project_id, series_id, name, description, project_type,
                animation_style_id, orientation, width, height, fps,
                default_language, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pid,
                payload.series_id,
                payload.name.strip(),
                payload.description.strip(),
                payload.project_type,
                payload.animation_style_id,
                payload.orientation.upper(),
                w,
                h,
                payload.fps,
                payload.default_language,
                now,
                now,
            ),
        )
        # Create default Episode 01 so script/scene workflow works smoothly immediately
        ep_id = new_id("ep")
        conn.execute(
            """
            INSERT INTO episodes (episode_id, project_id, episode_number, title, synopsis, status, created_at, updated_at)
            VALUES (?, ?, 1, ?, ?, 'draft', ?, ?)
            """,
            (ep_id, pid, "Episode 01" if payload.project_type == "Animated Series" else "Main Production", "", now, now),
        )
        proj = dict(conn.execute("SELECT * FROM projects WHERE project_id = ?", (pid,)).fetchone())

    proj_dir = get_project_dir(pid)
    (proj_dir / "project.json").write_text(json.dumps(proj, indent=2), encoding="utf-8")
    return proj


@router.get("/projects/{project_id}")
def get_project(project_id: str) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Project not found")
        proj = dict(row)
        episodes = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM episodes WHERE project_id = ? ORDER BY episode_number ASC",
                (project_id,),
            ).fetchall()
        ]
        proj["episodes"] = episodes
        if proj.get("series_id"):
            s_row = conn.execute("SELECT * FROM series WHERE series_id = ?", (proj["series_id"],)).fetchone()
            if s_row:
                sd = dict(s_row)
                sd["locations"] = json.loads(sd.pop("locations_json") or "[]")
                proj["series"] = sd
        return proj


@router.patch("/projects/{project_id}")
def update_project(project_id: str, payload: ProjectUpdate) -> dict[str, Any]:
    data = payload.model_dump(exclude_unset=True)
    if not data:
        return get_project(project_id)
    if "width" in data and data["width"]:
        data["width"] = data["width"] if data["width"] % 2 == 0 else data["width"] + 1
    if "height" in data and data["height"]:
        data["height"] = data["height"] if data["height"] % 2 == 0 else data["height"] + 1
    data["updated_at"] = utc_now()
    cols = ", ".join(f"{k} = ?" for k in data)
    vals = list(data.values()) + [project_id]
    with db_session() as conn:
        res = conn.execute(f"UPDATE projects SET {cols} WHERE project_id = ?", vals)
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Project not found")
    return get_project(project_id)


@router.delete("/projects/{project_id}")
def delete_project(project_id: str) -> dict[str, str]:
    with db_session() as conn:
        res = conn.execute("DELETE FROM projects WHERE project_id = ?", (project_id,))
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Project not found")
    pdir = PROJECTS_DIR / project_id
    if pdir.exists():
        shutil.rmtree(pdir, ignore_errors=True)
    return {"deleted": project_id}


@router.post("/projects/{project_id}/backup")
def backup_project(project_id: str) -> dict[str, str]:
    proj = get_project(project_id)
    proj_dir = get_project_dir(project_id)
    with db_session() as conn:
        snapshot = {
            "project": proj,
            "characters": [dict(r) for r in conn.execute("SELECT * FROM characters WHERE project_id = ?", (project_id,)).fetchall()],
            "voices": [dict(r) for r in conn.execute("SELECT * FROM voice_profiles WHERE project_id = ?", (project_id,)).fetchall()],
            "scripts": [dict(r) for r in conn.execute("SELECT * FROM scripts WHERE project_id = ?", (project_id,)).fetchall()],
            "scenes": [dict(r) for r in conn.execute("SELECT * FROM scenes WHERE project_id = ?", (project_id,)).fetchall()],
        }
    snap_path = proj_dir / "backups" / "metadata_snapshot.json"
    snap_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")

    stamp = utc_now().replace(":", "-").split(".")[0]
    zip_path = proj_dir / "backups" / f"{project_id}_backup_{stamp}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in proj_dir.rglob("*"):
            if file.is_file() and "backups" not in file.parts:
                zf.write(file, arcname=file.relative_to(proj_dir))
        zf.write(snap_path, arcname="metadata_snapshot.json")

    return {"backup_path": str(zip_path), "filename": zip_path.name}


@router.get("/series")
def list_series() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM series ORDER BY updated_at DESC").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["locations"] = json.loads(d.pop("locations_json") or "[]")
            proj = conn.execute("SELECT project_id FROM projects WHERE series_id = ? LIMIT 1", (d["series_id"],)).fetchone()
            d["project_id"] = proj["project_id"] if proj else None
            if d["project_id"]:
                d["episode_count"] = conn.execute(
                    "SELECT COUNT(*) FROM episodes WHERE project_id = ?", (d["project_id"],)
                ).fetchone()[0]
                d["character_count"] = conn.execute(
                    "SELECT COUNT(*) FROM characters WHERE project_id = ?", (d["project_id"],)
                ).fetchone()[0]
            out.append(d)
        return out


@router.post("/series")
def create_series(payload: SeriesCreate) -> dict[str, Any]:
    sid = new_id("series")
    now = utc_now()
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO series (series_id, title, description, world_settings, locations_json, default_style_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                payload.title.strip(),
                payload.description.strip(),
                payload.world_settings.strip(),
                json.dumps(payload.locations),
                payload.default_style_id,
                now,
                now,
            ),
        )
    # Automatically create an isolated Series Project so all episodes share its Character Bible & Voice Profiles
    proj = create_project(
        ProjectCreate(
            name=payload.title.strip(),
            description=payload.description.strip() or payload.world_settings.strip(),
            project_type="Animated Series",
            animation_style_id=payload.default_style_id,
            orientation=payload.orientation,
            width=payload.width,
            height=payload.height,
            fps=payload.fps,
            default_language=payload.default_language,
            series_id=sid,
        )
    )
    return {"series_id": sid, "title": payload.title.strip(), "project": proj}


@router.get("/projects/{project_id}/episodes")
def list_episodes(project_id: str) -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM episodes WHERE project_id = ? ORDER BY episode_number ASC",
            (project_id,),
        ).fetchall()
        return [dict(r) for r in rows]


@router.post("/projects/{project_id}/episodes")
def create_episode(project_id: str, payload: EpisodeCreate) -> dict[str, Any]:
    now = utc_now()
    with db_session() as conn:
        proj = conn.execute("SELECT project_id FROM projects WHERE project_id = ?", (project_id,)).fetchone()
        if not proj:
            raise HTTPException(status_code=404, detail="Project not found")
        ep_num = payload.episode_number
        if ep_num is None:
            max_num = conn.execute(
                "SELECT COALESCE(MAX(episode_number), 0) FROM episodes WHERE project_id = ?",
                (project_id,),
            ).fetchone()[0]
            ep_num = int(max_num) + 1
        eid = new_id("ep")
        conn.execute(
            """
            INSERT INTO episodes (episode_id, project_id, episode_number, title, synopsis, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 'draft', ?, ?)
            """,
            (eid, project_id, ep_num, payload.title.strip(), payload.synopsis.strip(), now, now),
        )
        return dict(conn.execute("SELECT * FROM episodes WHERE episode_id = ?", (eid,)).fetchone())


@router.patch("/episodes/{episode_id}")
def update_episode(episode_id: str, payload: EpisodeUpdate) -> dict[str, Any]:
    data = payload.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(status_code=400, detail="No fields to update")
    data["updated_at"] = utc_now()
    cols = ", ".join(f"{k} = ?" for k in data)
    with db_session() as conn:
        res = conn.execute(f"UPDATE episodes SET {cols} WHERE episode_id = ?", list(data.values()) + [episode_id])
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Episode not found")
        return dict(conn.execute("SELECT * FROM episodes WHERE episode_id = ?", (episode_id,)).fetchone())


@router.delete("/episodes/{episode_id}")
def delete_episode(episode_id: str) -> dict[str, str]:
    with db_session() as conn:
        res = conn.execute("DELETE FROM episodes WHERE episode_id = ?", (episode_id,))
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Episode not found")
    return {"deleted": episode_id}
