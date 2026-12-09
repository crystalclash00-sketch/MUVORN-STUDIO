"""Orchestrates TTS voice generation, audio mixing, subtitle creation, and 2D rigged scene animation."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Callable

from backend.config import get_project_dir
from backend.database import db_session, utc_now
from engine.animation_engine.scene_compositor import render_animated_scene_video
from engine.audio_engine.audio_pipeline import (
    ensure_builtin_bgm,
    mix_scene_audio,
    mux_video_and_audio,
    write_srt_subtitles,
)
from engine.voice_engine.tts_manager import synthesize_speech


def _load_json(raw: str | None, default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default


def generate_single_scene(
    scene_id: str,
    *,
    cancel_event: threading.Event | None = None,
    progress_cb: Callable[[float, str], None] | None = None,
) -> dict[str, Any]:
    """Generate dialogue TTS, audio mix, subtitles, and animated preview MP4 for one scene."""
    with db_session() as conn:
        sc_row = conn.execute("SELECT * FROM scenes WHERE scene_id = ?", (scene_id,)).fetchone()
        if not sc_row:
            raise ValueError(f"Scene {scene_id} not found")
        scene = dict(sc_row)
        proj_row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (scene["project_id"],)).fetchone()
        if not proj_row:
            raise ValueError(f"Project {scene['project_id']} not found")
        project = dict(proj_row)

        chars = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM characters WHERE project_id = ? ORDER BY created_at ASC",
                (project["project_id"],),
            ).fetchall()
        ]
        voices = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM voice_profiles WHERE project_id = ?",
                (project["project_id"],),
            ).fetchall()
        ]
        conn.execute(
            "UPDATE scenes SET status = 'generating', error_message = '', updated_at = ? WHERE scene_id = ?",
            (utc_now(), scene_id),
        )

    project_id = project["project_id"]
    proj_dir = get_project_dir(project_id)
    scene_dir = proj_dir / "scenes" / scene_id
    audio_dir = scene_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    try:
        if progress_cb:
            progress_cb(10.0, f"Generating voices for Scene {scene['scene_number']:02d}...")

        scene_data = {
            **scene,
            "characters": _load_json(scene.get("characters_json"), []),
            "dialogue": _load_json(scene.get("dialogue_json"), []),
            "camera_settings": _load_json(scene.get("camera_settings_json"), {}),
            "animation_settings": _load_json(scene.get("animation_settings_json"), {}),
            "audio_settings": _load_json(scene.get("audio_settings_json"), {}),
            "transition_settings": _load_json(scene.get("transition_settings_json"), {}),
        }

        char_by_name = {c["name"].lower(): c for c in chars}
        voice_by_char = {v["character_id"]: v for v in voices if v.get("character_id")}

        speech_segments: list[dict[str, Any]] = []
        dialogue_segments: list[dict[str, Any]] = []
        subtitle_entries: list[dict[str, Any]] = []

        cursor_t = 0.65

        # Optional narration at scene opening
        narration_segment: dict[str, Any] | None = None
        narration_text = (scene_data.get("narration") or "").strip()
        if narration_text:
            nar_wav = audio_dir / "narration.wav"
            res = synthesize_speech(
                text=narration_text,
                output_wav=nar_wav,
                backend="sapi5",
                voice_type="Microsoft David Desktop",
                pitch=0.95,
                speed=0.97,
                emotion="narration",
                language=project.get("default_language", "English"),
            )
            dur = max(0.8, res["duration"])
            narration_segment = {
                "speaker": "Narrator",
                "text": narration_text,
                "start": cursor_t,
                "end": cursor_t + dur,
                "audio_path": str(nar_wav),
                "volume": 1.0,
            }
            speech_segments.append(narration_segment)
            subtitle_entries.append({"start": cursor_t, "end": cursor_t + dur, "speaker": None, "text": narration_text})
            cursor_t += dur + 0.45

        # Synthesize each dialogue line using the character's persistent Voice Profile
        for idx, line in enumerate(scene_data["dialogue"]):
            if cancel_event and cancel_event.is_set():
                raise RuntimeError("Cancelled during TTS generation")
            speaker = (line.get("speaker") or "Character").strip()
            text = (line.get("text") or "").strip()
            if not text:
                continue
            emotion = line.get("emotion") or "calm"
            ch = char_by_name.get(speaker.lower())
            vp = voice_by_char.get(ch["character_id"]) if ch else None

            wav_path = audio_dir / f"line_{idx:02d}_{speaker.lower().replace(' ', '_')}.wav"
            pron = _load_json(vp.get("pronunciation_json"), {}) if vp else {}
            tts_res = synthesize_speech(
                text=text,
                output_wav=wav_path,
                backend=(vp.get("backend") if vp else "sapi5"),
                voice_type=(vp.get("voice_type") if vp else ("Microsoft Zira Desktop" if idx % 2 else "Microsoft David Desktop")),
                model_name=(vp.get("model_name") if vp else ""),
                pitch=float(vp.get("pitch", 1.0)) if vp else 1.0,
                speed=float(vp.get("speed", 1.0)) if vp else 1.0,
                emotion=emotion or (vp.get("emotion") if vp else "calm"),
                language=(vp.get("language") if vp else project.get("default_language", "English")),
                pronunciation=pron,
            )
            dur = max(0.7, tts_res["duration"])
            seg = {
                "speaker": speaker,
                "text": text,
                "emotion": emotion,
                "start": cursor_t,
                "end": cursor_t + dur,
                "audio_path": str(wav_path),
                "volume": 1.05,
            }
            dialogue_segments.append(seg)
            speech_segments.append(seg)
            subtitle_entries.append({"start": cursor_t, "end": cursor_t + dur, "speaker": speaker, "text": text})
            cursor_t += dur + 0.42

        total_duration = max(float(scene_data.get("duration") or 4.0), cursor_t + 0.6)

        if progress_cb:
            progress_cb(35.0, f"Mixing multi-track audio for Scene {scene['scene_number']:02d}...")

        bgm_mood = scene_data.get("audio_settings", {}).get("bgm_mood") or "ambient"
        bgm_vol = float(scene_data.get("audio_settings", {}).get("bgm_volume", 0.22))
        bgm_wav = ensure_builtin_bgm(bgm_mood, duration=max(12.0, total_duration + 2.0))

        mixed_wav = scene_dir / "audio_mix.wav"
        mix_scene_audio(
            output_wav=mixed_wav,
            duration=total_duration,
            speech_segments=speech_segments,
            bgm_path=bgm_wav,
            bgm_volume=bgm_vol,
            normalize=True,
        )

        srt_path = scene_dir / "subtitles.srt"
        write_srt_subtitles(subtitle_entries, srt_path)

        if progress_cb:
            progress_cb(50.0, f"Rendering animated characters for Scene {scene['scene_number']:02d}...")

        custom_bg = None
        if scene.get("background_asset"):
            cand = Path(scene["background_asset"])
            if not cand.is_absolute():
                cand = proj_dir / cand
            if cand.exists():
                custom_bg = cand

        silent_mp4 = scene_dir / "silent.mp4"
        render_animated_scene_video(
            output_mp4=silent_mp4,
            width=int(project["width"]),
            height=int(project["height"]),
            fps=int(project["fps"]),
            duration=total_duration,
            style_id=project["animation_style_id"],
            scene=scene_data,
            characters=chars,
            dialogue_segments=dialogue_segments,
            narration_segment=narration_segment,
            custom_bg_path=custom_bg,
            cancel_event=cancel_event,
            progress_cb=(lambda pct: progress_cb(50.0 + pct * 0.4, f"Animating Scene {scene['scene_number']:02d} ({pct:.0f}%)")) if progress_cb else None,
        )

        if progress_cb:
            progress_cb(92.0, f"Muxing audio and video for Scene {scene['scene_number']:02d}...")

        final_scene_mp4 = scene_dir / f"scene_{scene['scene_number']:02d}.mp4"
        mux_video_and_audio(silent_mp4, mixed_wav, final_scene_mp4)
        if silent_mp4.exists():
            silent_mp4.unlink(missing_ok=True)

        rel_video = final_scene_mp4.relative_to(proj_dir).as_posix()
        rel_audio = mixed_wav.relative_to(proj_dir).as_posix()
        rel_srt = srt_path.relative_to(proj_dir).as_posix()

        with db_session() as conn:
            conn.execute(
                """
                UPDATE scenes SET
                    duration = ?,
                    status = 'ready',
                    preview_video_path = ?,
                    audio_mix_path = ?,
                    subtitle_path = ?,
                    error_message = '',
                    updated_at = ?
                WHERE scene_id = ?
                """,
                (round(total_duration, 2), rel_video, rel_audio, rel_srt, utc_now(), scene_id),
            )
            updated = dict(conn.execute("SELECT * FROM scenes WHERE scene_id = ?", (scene_id,)).fetchone())

        if progress_cb:
            progress_cb(100.0, f"Scene {scene['scene_number']:02d} ready")
        return updated

    except Exception as exc:
        with db_session() as conn:
            conn.execute(
                "UPDATE scenes SET status = 'failed', error_message = ?, updated_at = ? WHERE scene_id = ?",
                (str(exc), utc_now(), scene_id),
            )
        raise
