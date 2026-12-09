"""Render Queue and Export Studio routes."""

from __future__ import annotations

import threading
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.database import db_session, new_id
from backend.jobs import job_manager
from engine.render_engine.renderer import export_project_video

router = APIRouter(prefix="/api", tags=["render"])


class ExportRequest(BaseModel):
    episode_id: str | None = None
    resolution: str = "1080p"  # 720p, 1080p, 4k, custom
    aspect_ratio: str = "16:9"  # 16:9, 9:16, 1:1, custom
    width: int | None = None
    height: int | None = None
    fps: int = 24
    burn_subtitles: bool = False
    sync: bool = False


def _resolve_dimensions(req: ExportRequest, proj_w: int, proj_h: int) -> tuple[int, int]:
    if req.width and req.height:
        return req.width, req.height
    ar = req.aspect_ratio.strip()
    res = req.resolution.lower().strip()
    if res == "4k":
        if ar == "9:16":
            return 2160, 3840
        if ar == "1:1":
            return 2160, 2160
        return 3840, 2160
    if res == "720p":
        if ar == "9:16":
            return 720, 1280
        if ar == "1:1":
            return 720, 720
        return 1280, 720
    if res == "1080p":
        if ar == "9:16":
            return 1080, 1920
        if ar == "1:1":
            return 1080, 1080
        return 1920, 1080
    return proj_w, proj_h


@router.get("/jobs")
def list_jobs(project_id: str | None = None) -> list[dict[str, Any]]:
    jobs = job_manager.list_jobs(project_id)
    for j in jobs:
        out = j.get("output_path") or ""
        if out.endswith(".mp4") and j.get("project_id"):
            fname = out.replace("\\", "/").split("/")[-1]
            if "renders" in out.replace("\\", "/"):
                j["download_url"] = f"/media/projects/{j['project_id']}/renders/{fname}"
    return jobs


@router.get("/jobs/{job_id}")
def get_job(job_id: str) -> dict[str, Any]:
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> dict[str, Any]:
    ok = job_manager.cancel_job(job_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Job not found")
    return job_manager.get_job(job_id) or {"job_id": job_id, "status": "cancelled"}


@router.post("/projects/{project_id}/export")
def export_video(project_id: str, req: ExportRequest) -> dict[str, Any]:
    with db_session() as conn:
        proj = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
        if not proj:
            raise HTTPException(status_code=404, detail="Project not found")
        project = dict(proj)

    w, h = _resolve_dimensions(req, int(project["width"]), int(project["height"]))
    fname = f"muvorn_export_{w}x{h}_{req.fps}fps_{new_id('exp')}.mp4"

    if req.sync:
        out_path = export_project_video(
            project_id=project_id,
            episode_id=req.episode_id,
            target_width=w,
            target_height=h,
            target_fps=req.fps,
            burn_subtitles=req.burn_subtitles,
            output_filename=fname,
        )
        return {
            "mode": "sync",
            "output_path": str(out_path),
            "filename": out_path.name,
            "download_url": f"/media/projects/{project_id}/renders/{out_path.name}",
            "width": w,
            "height": h,
            "fps": req.fps,
        }

    def _worker(job_id: str, cancel_ev: threading.Event) -> str:
        out = export_project_video(
            project_id=project_id,
            episode_id=req.episode_id,
            target_width=w,
            target_height=h,
            target_fps=req.fps,
            burn_subtitles=req.burn_subtitles,
            output_filename=fname,
            cancel_event=cancel_ev,
            progress_cb=lambda pct, msg: job_manager.update_job(job_id, progress=pct, message=msg),
        )
        return str(out)

    job = job_manager.submit_job(
        project_id=project_id,
        episode_id=req.episode_id,
        job_type="video_export",
        params={"width": w, "height": h, "fps": req.fps, "aspect_ratio": req.aspect_ratio, "filename": fname},
        worker=_worker,
    )
    return {"mode": "async", "job": job}
