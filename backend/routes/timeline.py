"""Timeline Editor routes: multi-track timeline inspection, trimming, volumes, and subtitle editing."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.config import get_project_dir
from backend.database import db_session, new_id, utc_now
from engine.audio_engine.audio_pipeline import write_srt_subtitles

router = APIRouter(prefix="/api", tags=["timeline"])


class TimelineUpdatePayload(BaseModel):
    episode_id: str | None = None
    tracks: list[dict[str, Any]] = Field(default_factory=list)


def _build_default_timeline(project_id: str, episode_id: str | None) -> dict[str, Any]:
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

    scenes = [dict(r) for r in rows]
    video_clips = []
    char_clips = []
    dialogue_clips = []
    narration_clips = []
    bgm_clips = []
    sfx_clips = []
    subtitle_clips = []

    t_cursor = 0.0
    for sc in scenes:
        dur = float(sc.get("duration") or 5.0)
        sc_id = sc["scene_id"]
        trans = json.loads(sc.get("transition_settings_json") or "{}")
        audio_cfg = json.loads(sc.get("audio_settings_json") or "{}")
        chars = json.loads(sc.get("characters_json") or "[]")
        dialogue = json.loads(sc.get("dialogue_json") or "[]")

        video_clips.append({
            "clip_id": f"vid_{sc_id}",
            "scene_id": sc_id,
            "label": f"S{sc['scene_number']:02d}: {sc['title']}",
            "start": round(t_cursor, 2),
            "duration": round(dur, 2),
            "trim_start": 0.0,
            "transition": trans.get("type", "cut"),
            "status": sc["status"],
            "media_url": f"/media/projects/{project_id}/{sc['preview_video_path']}" if sc.get("preview_video_path") else None,
        })
        char_clips.append({
            "clip_id": f"chr_{sc_id}",
            "scene_id": sc_id,
            "label": ", ".join(chars) if chars else "No assigned characters",
            "start": round(t_cursor, 2),
            "duration": round(dur, 2),
        })
        d_offset = t_cursor + 0.65
        for idx, dl in enumerate(dialogue):
            d_dur = max(1.0, len(dl.get("text", "").split()) / 2.2)
            dialogue_clips.append({
                "clip_id": f"dlg_{sc_id}_{idx}",
                "scene_id": sc_id,
                "speaker": dl.get("speaker", "Character"),
                "label": f"{dl.get('speaker', 'Char')}: {dl.get('text', '')}",
                "text": dl.get("text", ""),
                "start": round(d_offset, 2),
                "duration": round(min(d_dur, max(0.8, dur - 0.5)), 2),
            })
            subtitle_clips.append({
                "clip_id": f"sub_{sc_id}_{idx}",
                "scene_id": sc_id,
                "speaker": dl.get("speaker", ""),
                "text": dl.get("text", ""),
                "start": round(d_offset, 2),
                "duration": round(min(d_dur, max(0.8, dur - 0.5)), 2),
            })
            d_offset += d_dur + 0.35

        if sc.get("narration"):
            narration_clips.append({
                "clip_id": f"nar_{sc_id}",
                "scene_id": sc_id,
                "label": sc["narration"],
                "start": round(t_cursor + 0.4, 2),
                "duration": round(min(dur - 0.5, max(1.5, len(sc["narration"].split()) / 2.2)), 2),
            })

        bgm_clips.append({
            "clip_id": f"bgm_{sc_id}",
            "scene_id": sc_id,
            "label": f"BGM: {audio_cfg.get('bgm_mood', 'ambient')}",
            "start": round(t_cursor, 2),
            "duration": round(dur, 2),
            "volume": float(audio_cfg.get("bgm_volume", 0.22)),
        })
        sfx_clips.append({
            "clip_id": f"sfx_{sc_id}",
            "scene_id": sc_id,
            "label": f"Ambience: {audio_cfg.get('ambience', sc.get('location') or 'room')}",
            "start": round(t_cursor, 2),
            "duration": round(dur, 2),
        })
        t_cursor += dur

    tracks = [
        {"track_type": "video", "label": "Video", "volume": 1.0, "muted": False, "clips": video_clips},
        {"track_type": "character_animation", "label": "Character Animation", "volume": 1.0, "muted": False, "clips": char_clips},
        {"track_type": "dialogue", "label": "Dialogue", "volume": 1.0, "muted": False, "clips": dialogue_clips},
        {"track_type": "narration", "label": "Narration", "volume": 1.0, "muted": False, "clips": narration_clips},
        {"track_type": "bgm", "label": "Background Music", "volume": 0.25, "muted": False, "clips": bgm_clips},
        {"track_type": "sfx", "label": "Sound Effects", "volume": 0.6, "muted": False, "clips": sfx_clips},
        {"track_type": "subtitles", "label": "Subtitles", "volume": 1.0, "muted": False, "clips": subtitle_clips},
    ]
    return {"project_id": project_id, "episode_id": episode_id, "total_duration": round(t_cursor, 2), "tracks": tracks}


@router.get("/projects/{project_id}/timeline")
def get_timeline(project_id: str, episode_id: str | None = None) -> dict[str, Any]:
    with db_session() as conn:
        proj = conn.execute("SELECT project_id FROM projects WHERE project_id = ?", (project_id,)).fetchone()
        if not proj:
            raise HTTPException(status_code=404, detail="Project not found")
        saved = conn.execute(
            "SELECT * FROM timeline_tracks WHERE project_id = ? AND (? IS NULL OR episode_id = ?)",
            (project_id, episode_id, episode_id),
        ).fetchall()
        saved_by_type = {r["track_type"]: dict(r) for r in saved}

    timeline = _build_default_timeline(project_id, episode_id)
    for tr in timeline["tracks"]:
        if tr["track_type"] in saved_by_type:
            s = saved_by_type[tr["track_type"]]
            tr["volume"] = s["volume"]
            tr["muted"] = bool(s["muted"])
            try:
                saved_clips = json.loads(s.get("clips_json") or "[]")
                if saved_clips:
                    tr["clips"] = saved_clips
            except Exception:
                pass
    return timeline


@router.put("/projects/{project_id}/timeline")
def save_timeline(project_id: str, payload: TimelineUpdatePayload) -> dict[str, Any]:
    now = utc_now()
    proj_dir = get_project_dir(project_id)
    with db_session() as conn:
        for tr in payload.tracks:
            ttype = tr.get("track_type", "video")
            existing = conn.execute(
                "SELECT track_id FROM timeline_tracks WHERE project_id = ? AND track_type = ? AND (? IS NULL OR episode_id = ?)",
                (project_id, ttype, payload.episode_id, payload.episode_id),
            ).fetchone()
            if existing:
                conn.execute(
                    "UPDATE timeline_tracks SET clips_json = ?, volume = ?, muted = ?, updated_at = ? WHERE track_id = ?",
                    (json.dumps(tr.get("clips", [])), float(tr.get("volume", 1.0)), 1 if tr.get("muted") else 0, now, existing["track_id"]),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO timeline_tracks (track_id, project_id, episode_id, track_type, label, clips_json, volume, muted, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_id("trk"), project_id, payload.episode_id, ttype,
                        tr.get("label", ttype.title()), json.dumps(tr.get("clips", [])),
                        float(tr.get("volume", 1.0)), 1 if tr.get("muted") else 0, now,
                    ),
                )

            # Persist subtitle edits back to scene SRT files
            if ttype == "subtitles":
                by_scene: dict[str, list[dict[str, Any]]] = {}
                for c in tr.get("clips", []):
                    sid = c.get("scene_id")
                    if sid:
                        by_scene.setdefault(sid, []).append({
                            "start": max(0.0, float(c.get("start", 0.0))),
                            "end": max(0.5, float(c.get("start", 0.0)) + float(c.get("duration", 2.0))),
                            "speaker": c.get("speaker"),
                            "text": c.get("text", ""),
                        })
                for sid, entries in by_scene.items():
                    srt_out = proj_dir / "scenes" / sid / "subtitles.srt"
                    write_srt_subtitles(entries, srt_out)

    return get_timeline(project_id, payload.episode_id)
