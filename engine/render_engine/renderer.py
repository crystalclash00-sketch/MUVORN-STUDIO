"""FFmpeg final video assembly, scaling, FPS conversion, transitions, subtitles, and safe cancellation."""

from __future__ import annotations

import json
import subprocess
import threading
from pathlib import Path
from typing import Any, Callable

from backend.config import FFMPEG_BIN, get_project_dir
from backend.database import db_session
from engine.audio_engine.audio_pipeline import write_srt_subtitles
from engine.scene_generator.generator import generate_single_scene


def _parse_srt_seconds(ts: str) -> float:
    hms, ms = ts.strip().split(",")
    h, m, s = [int(x) for x in hms.split(":")]
    return h * 3600 + m * 60 + s + int(ms) / 1000.0


def _merge_scene_subtitles(scene_rows: list[dict[str, Any]], proj_dir: Path, out_srt: Path) -> Path | None:
    entries: list[dict[str, Any]] = []
    offset = 0.0
    for sc in scene_rows:
        rel_srt = sc.get("subtitle_path") or ""
        dur = float(sc.get("duration") or 5.0)
        if rel_srt:
            p = proj_dir / rel_srt
            if p.exists():
                blocks = p.read_text(encoding="utf-8", errors="ignore").strip().split("\n\n")
                for b in blocks:
                    lines = [ln.strip() for ln in b.splitlines() if ln.strip()]
                    if len(lines) >= 3 and "-->" in lines[1]:
                        t0, t1 = [x.strip() for x in lines[1].split("-->")]
                        entries.append({
                            "start": offset + _parse_srt_seconds(t0),
                            "end": offset + _parse_srt_seconds(t1),
                            "speaker": None,
                            "text": " ".join(lines[2:]),
                        })
        offset += dur
    if not entries:
        return None
    return write_srt_subtitles(entries, out_srt)


def export_project_video(
    *,
    project_id: str,
    episode_id: str | None = None,
    target_width: int | None = None,
    target_height: int | None = None,
    target_fps: int | None = None,
    burn_subtitles: bool = False,
    output_filename: str = "final_export.mp4",
    cancel_event: threading.Event | None = None,
    progress_cb: Callable[[float, str], None] | None = None,
) -> Path:
    """Assemble and encode all scenes in an episode/project into a final H.264/AAC MP4."""
    if not FFMPEG_BIN:
        raise RuntimeError("FFmpeg not found; cannot export video.")

    with db_session() as conn:
        proj = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
        if not proj:
            raise ValueError(f"Project {project_id} not found")
        project = dict(proj)

        if episode_id:
            sc_rows = conn.execute(
                "SELECT * FROM scenes WHERE project_id = ? AND episode_id = ? ORDER BY scene_number ASC",
                (project_id, episode_id),
            ).fetchall()
        else:
            sc_rows = conn.execute(
                "SELECT * FROM scenes WHERE project_id = ? ORDER BY scene_number ASC",
                (project_id,),
            ).fetchall()
        scenes = [dict(r) for r in sc_rows]

    if not scenes:
        raise ValueError("No scenes found to export. Add or analyze a script first.")

    proj_dir = get_project_dir(project_id)
    w = int(target_width or project["width"])
    h = int(target_height or project["height"])
    w = w if w % 2 == 0 else w + 1
    h = h if h % 2 == 0 else h + 1
    fps = int(target_fps or project["fps"])

    # Ensure every scene has a rendered clip (preserving any already-completed clips)
    prepared_scenes: list[dict[str, Any]] = []
    n_scenes = len(scenes)
    for idx, sc in enumerate(scenes):
        if cancel_event and cancel_event.is_set():
            raise RuntimeError("Export cancelled by user (completed scenes preserved)")
        rel_vid = sc.get("preview_video_path") or ""
        vid_path = (proj_dir / rel_vid) if rel_vid else None
        if not vid_path or not vid_path.exists() or sc.get("status") != "ready":
            if progress_cb:
                progress_cb(5.0 + (idx / n_scenes) * 55.0, f"Generating missing Scene {sc['scene_number']:02d}...")
            sc = generate_single_scene(sc["scene_id"], cancel_event=cancel_event)
        prepared_scenes.append(sc)

    if progress_cb:
        progress_cb(65.0, "Normalizing scene clips for final assembly...")

    renders_dir = proj_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)
    temp_norm_clips: list[Path] = []

    for idx, sc in enumerate(prepared_scenes):
        if cancel_event and cancel_event.is_set():
            raise RuntimeError("Export cancelled by user (completed scenes preserved)")
        src = proj_dir / sc["preview_video_path"]
        norm_clip = renders_dir / f"_norm_{sc['scene_id']}.mp4"
        vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=#09090B,fps={fps},format=yuv420p"
        cmd = [
            FFMPEG_BIN, "-y", "-loglevel", "error",
            "-i", str(src),
            "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
            str(norm_clip),
        ]
        err_log = renders_dir / f"_norm_{sc['scene_id']}.log"
        with err_log.open("w+", encoding="utf-8", errors="ignore") as err_fh:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=err_fh)
            while proc.poll() is None:
                if cancel_event and cancel_event.is_set():
                    proc.terminate()
                    raise RuntimeError("Export cancelled by user")
                threading.Event().wait(0.15)
            if proc.returncode != 0:
                err_fh.seek(0)
                err = err_fh.read()
                raise RuntimeError(f"Failed normalizing scene {sc['scene_number']}: {err[-300:]}")
        err_log.unlink(missing_ok=True)
        temp_norm_clips.append(norm_clip)

    if progress_cb:
        progress_cb(82.0, "Encoding final MP4 master...")

    merged_srt = _merge_scene_subtitles(prepared_scenes, proj_dir, renders_dir / Path(output_filename).with_suffix(".srt").name)

    concat_list = renders_dir / "_concat_list.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.as_posix()}'" for p in temp_norm_clips),
        encoding="utf-8",
    )

    out_path = renders_dir / output_filename
    cmd_final = [FFMPEG_BIN, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_list)]
    if burn_subtitles and merged_srt and merged_srt.exists():
        # Escape Windows colon for FFmpeg subtitles filter
        srt_escaped = merged_srt.as_posix().replace(":", "\\:")
        cmd_final.extend(["-vf", f"subtitles='{srt_escaped}'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19"])
    else:
        cmd_final.extend(["-c:v", "copy"])
    cmd_final.extend(["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_path)])

    final_err_log = renders_dir / "_final_export.log"
    with final_err_log.open("w+", encoding="utf-8", errors="ignore") as err_fh:
        proc_final = subprocess.Popen(cmd_final, stdout=subprocess.DEVNULL, stderr=err_fh)
        while proc_final.poll() is None:
            if cancel_event and cancel_event.is_set():
                proc_final.terminate()
                raise RuntimeError("Export cancelled by user")
            threading.Event().wait(0.2)
        if proc_final.returncode != 0:
            err_fh.seek(0)
            err = err_fh.read()
        else:
            err = ""

    # Clean up temporary normalized intermediates
    for p in temp_norm_clips:
        p.unlink(missing_ok=True)
    concat_list.unlink(missing_ok=True)
    final_err_log.unlink(missing_ok=True)

    if proc_final.returncode != 0:
        raise RuntimeError(f"Final FFmpeg encode failed: {err[-400:]}")

    if progress_cb:
        progress_cb(100.0, f"Export complete: {out_path.name}")
    return out_path
