"""Style-aware parallax environment & camera compositor piping animated frames to FFmpeg."""

from __future__ import annotations

import math
import subprocess
import threading
from pathlib import Path
from typing import Any, Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from backend.config import FFMPEG_BIN
from engine.animation_engine.character_rig import compute_audio_rms_envelope, draw_animated_character

STYLE_THEMES = {
    "style_3d_cartoon": {"sky_top": (18, 32, 68), "sky_bot": (56, 128, 198), "ground": (44, 54, 78), "accent": (0, 240, 255)},
    "style_anime": {"sky_top": (22, 20, 64), "sky_bot": (132, 84, 188), "ground": (34, 34, 58), "accent": (236, 72, 153)},
    "style_2d_cartoon": {"sky_top": (28, 72, 138), "sky_bot": (98, 182, 224), "ground": (52, 64, 82), "accent": (250, 204, 21)},
    "style_roblox": {"sky_top": (32, 118, 214), "sky_bot": (124, 198, 252), "ground": (58, 112, 68), "accent": (0, 240, 255)},
    "style_cinematic_3d": {"sky_top": (9, 10, 16), "sky_bot": (28, 34, 54), "ground": (18, 20, 28), "accent": (157, 78, 221)},
    "style_comic_book": {"sky_top": (24, 20, 34), "sky_bot": (188, 72, 92), "ground": (28, 28, 36), "accent": (251, 191, 36)},
    "style_fantasy": {"sky_top": (20, 14, 58), "sky_bot": (84, 44, 138), "ground": (26, 36, 56), "accent": (0, 240, 255)},
    "style_realistic_stylized": {"sky_top": (22, 34, 52), "sky_bot": (88, 112, 138), "ground": (42, 46, 52), "accent": (59, 130, 246)},
}


def _build_parallax_backdrop(
    width: int,
    height: int,
    location: str,
    style_id: str,
    custom_bg_path: Path | None = None,
) -> Image.Image:
    """Create a rich stylized environment layer (wider than frame for smooth camera pan)."""
    bw = int(width * 1.16)
    bh = int(height * 1.16)
    if custom_bg_path and custom_bg_path.exists():
        try:
            bg = Image.open(custom_bg_path).convert("RGB").resize((bw, bh), Image.Resampling.LANCZOS)
            return bg.convert("RGBA")
        except Exception:
            pass

    theme = STYLE_THEMES.get(style_id, STYLE_THEMES["style_3d_cartoon"])
    loc_low = (location or "").lower()
    is_interior = any(k in loc_low for k in ("basement", "room", "office", "hall", "kitchen", "inside", "attic", "lab"))
    is_forest = any(k in loc_low for k in ("forest", "woods", "park", "garden", "jungle"))

    top = np.array(theme["sky_top"], dtype=np.float32)
    bot = np.array(theme["sky_bot"], dtype=np.float32)
    if is_interior:
        top = top * 0.45
        bot = bot * 0.55

    horizon_y = int(bh * 0.68)
    grad = np.zeros((bh, bw, 3), dtype=np.uint8)
    t_vals = np.linspace(0.0, 1.0, horizon_y)[:, None, None]
    sky = (top * (1.0 - t_vals) + bot * t_vals).astype(np.uint8)
    grad[:horizon_y, :, :] = sky
    grad[horizon_y:, :, :] = np.array(theme["ground"], dtype=np.uint8)

    img = Image.fromarray(grad, mode="RGB").convert("RGBA")
    draw = ImageDraw.Draw(img, "RGBA")
    accent = theme["accent"]

    if is_interior:
        # Interior walls, beams, and warm/arcane lamp pool
        draw.rectangle([0, 0, bw, horizon_y], fill=(22, 24, 34, 150))
        for wx in range(0, bw, max(120, bw // 8)):
            draw.line([(wx, 0), (wx, horizon_y)], fill=(45, 48, 68, 120), width=4)
        # Hanging lamp / window glow
        lx = bw // 2
        ly = int(bh * 0.24)
        draw.ellipse([lx - 140, ly - 90, lx + 140, ly + 180], fill=accent + (38,))
        draw.polygon([(lx - 45, ly), (lx + 45, ly), (lx + 160, horizon_y), (lx - 160, horizon_y)], fill=(255, 220, 140, 24))
        # Floor perspective planks
        for fy in range(horizon_y, bh, max(24, (bh - horizon_y) // 5)):
            draw.line([(0, fy), (bw, fy)], fill=(12, 12, 18, 130), width=2)
    elif is_forest:
        # Distant layered trees
        for idx in range(14):
            tx = int((idx + 0.5) * bw / 14)
            th = int(bh * (0.28 + (idx % 3) * 0.08))
            draw.rectangle([tx - 10, horizon_y - th // 2, tx + 10, horizon_y + 8], fill=(38, 28, 24, 240))
            draw.polygon([(tx, horizon_y - th), (tx - 65, horizon_y - 20), (tx + 65, horizon_y - 20)], fill=(22, 68, 54, 235))
    else:
        # Town square / cityscape stylized silhouettes
        # Moon / sun orb
        orb_x, orb_y = int(bw * 0.78), int(bh * 0.22)
        orb_r = max(36, int(min(bw, bh) * 0.06))
        draw.ellipse([orb_x - orb_r * 2, orb_y - orb_r * 2, orb_x + orb_r * 2, orb_y + orb_r * 2], fill=accent + (30,))
        draw.ellipse([orb_x - orb_r, orb_y - orb_r, orb_x + orb_r, orb_y + orb_r], fill=(245, 240, 210, 210))

        num_b = 11
        b_w = bw // num_b
        for i in range(num_b):
            bx1 = i * b_w + 6
            bx2 = (i + 1) * b_w - 6
            bh_cur = int(bh * (0.22 + ((i * 37) % 5) * 0.06))
            by1 = horizon_y - bh_cur
            col = (26 + (i % 3) * 8, 30 + (i % 2) * 10, 48 + (i % 4) * 8, 245)
            draw.rectangle([bx1, by1, bx2, horizon_y], fill=col, outline=(12, 14, 22, 220), width=2)
            # Lit windows
            for wy in range(by1 + 22, horizon_y - 24, 34):
                for wx in range(bx1 + 14, bx2 - 18, 26):
                    if (wx + wy + i) % 3 != 0:
                        draw.rectangle([wx, wy, wx + 12, wy + 16], fill=(250, 210, 120, 175) if i % 2 == 0 else accent + (140,))

        # Cobblestone / town plaza perspective lines
        for px in range(-bw // 2, bw + bw // 2, max(80, bw // 10)):
            draw.line([(bw // 2, horizon_y), (px, bh)], fill=(255, 255, 255, 22), width=2)
        draw.line([(0, horizon_y), (bw, horizon_y)], fill=accent + (90,), width=3)

    # Roblox grid accent
    if "roblox" in style_id.lower():
        for gx in range(0, bw, 48):
            draw.line([(gx, horizon_y), (gx, bh)], fill=(255, 255, 255, 28), width=1)

    return img


def render_animated_scene_video(
    *,
    output_mp4: Path,
    width: int,
    height: int,
    fps: int,
    duration: float,
    style_id: str,
    scene: dict[str, Any],
    characters: list[dict[str, Any]],
    dialogue_segments: list[dict[str, Any]],
    narration_segment: dict[str, Any] | None = None,
    custom_bg_path: Path | None = None,
    cancel_event: threading.Event | None = None,
    progress_cb: Callable[[float], None] | None = None,
) -> Path:
    """Render an animated scene MP4 using 2D rigged characters, lip-sync, and camera motion."""
    if not FFMPEG_BIN:
        raise RuntimeError("FFmpeg binary not found; cannot render video.")

    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    # Ensure even dimensions for H.264 yuv420p
    w = width if width % 2 == 0 else width + 1
    h = height if height % 2 == 0 else height + 1
    total_frames = max(int(fps * 1.5), int(round(duration * fps)))

    # Precompute lip-sync envelopes for each dialogue segment
    seg_envelopes: list[tuple[float, float, str, str, str, np.ndarray]] = []
    for seg in dialogue_segments:
        s_t = float(seg["start"])
        e_t = float(seg["end"])
        seg_frames = max(1, int(round((e_t - s_t) * fps)))
        env = compute_audio_rms_envelope(Path(seg["audio_path"]) if seg.get("audio_path") else None, fps, seg_frames)
        seg_envelopes.append((s_t, e_t, seg["speaker"], seg.get("emotion", "calm"), seg.get("text", ""), env))

    backdrop = _build_parallax_backdrop(w, h, scene.get("location", ""), style_id, custom_bg_path)
    font = ImageFont.load_default()

    # Map scene characters to horizontal stage positions
    scene_char_names = scene.get("characters") or []
    char_by_name = {c["name"].lower(): c for c in characters}
    cast: list[dict[str, Any]] = []
    for cname in scene_char_names:
        c = char_by_name.get(cname.lower())
        if c:
            cast.append(c)
    if not cast and characters:
        cast = characters[:2]

    cmd = [
        FFMPEG_BIN,
        "-y",
        "-loglevel", "error",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{w}x{h}",
        "-r", str(fps),
        "-i", "-",
        "-an",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        str(output_mp4),
    ]

    stderr_log = output_mp4.with_suffix(".ffmpeg.log")
    with stderr_log.open("w+", encoding="utf-8", errors="ignore") as err_fh:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_fh)
        assert proc.stdin is not None

        try:
            for f_idx in range(total_frames):
                if cancel_event and cancel_event.is_set():
                    proc.terminate()
                    raise RuntimeError("Scene render cancelled")

                cur_t = f_idx / fps
                progress_frac = f_idx / max(1, total_frames - 1)

                # Determine active speaker & mouth openness at cur_t
                active_speaker = ""
                active_emotion = "calm"
                active_text = ""
                mouth_open = 0.0
                for s_t, e_t, sp, emo, txt, env in seg_envelopes:
                    if s_t <= cur_t <= e_t:
                        active_speaker = sp
                        active_emotion = emo
                        active_text = txt
                        local_f = min(len(env) - 1, max(0, int((cur_t - s_t) * fps)))
                        mouth_open = float(env[local_f])
                        break

                if not active_text and narration_segment:
                    ns = float(narration_segment.get("start", 0.0))
                    ne = float(narration_segment.get("end", 0.0))
                    if ns <= cur_t <= ne:
                        active_text = narration_segment.get("text", "")

                # Camera pan + subtle push-in / close-up on active speaker
                pan_x = int((backdrop.width - w) * (0.35 + 0.3 * progress_frac))
                pan_y = int((backdrop.height - h) * 0.5)
                frame_rgba = backdrop.crop((pan_x, pan_y, pan_x + w, pan_y + h)).copy()

                # Stage layout for characters
                base_scale = min(w, h) / 720.0
                ground_y = int(h * 0.88)
                n_cast = len(cast)
                for idx, ch in enumerate(cast):
                    if n_cast == 1:
                        cx = w // 2
                        facing = 1
                    else:
                        spacing = w * 0.44 / max(1, n_cast - 1)
                        cx = int(w * 0.28 + idx * spacing)
                        facing = 1 if cx < w // 2 else -1

                    # Entry slide on first 0.6s
                    if cur_t < 0.6:
                        slide = int((1.0 - cur_t / 0.6) * (70 * (-1 if idx % 2 == 0 else 1)))
                        cx += slide

                    is_sp = ch["name"].lower() == active_speaker.lower()
                    ch_scale = base_scale * (1.06 if is_sp else 0.96)
                    draw_animated_character(
                        frame_rgba,
                        ch,
                        cx=cx,
                        base_y=ground_y,
                        scale=ch_scale,
                        style_id=style_id,
                        frame_idx=f_idx,
                        fps=fps,
                        mouth_open=mouth_open if is_sp else 0.0,
                        is_speaking=is_sp,
                        emotion=active_emotion if is_sp else "calm",
                        facing=facing,
                    )

                # Cinematic camera zoom-in when a specific character speaks in close-up portion
                if active_speaker and (cur_t % 4.0) > 1.8 and n_cast > 1:
                    sp_idx = next((i for i, c in enumerate(cast) if c["name"].lower() == active_speaker.lower()), None)
                    if sp_idx is not None:
                        zoom = 1.14
                        zw, zh = int(w / zoom), int(h / zoom)
                        target_cx = int(w * 0.28 + sp_idx * (w * 0.44 / max(1, n_cast - 1)))
                        zx1 = max(0, min(w - zw, target_cx - zw // 2))
                        zy1 = max(0, min(h - zh, int(h * 0.34)))
                        frame_rgba = frame_rgba.crop((zx1, zy1, zx1 + zw, zy1 + zh)).resize((w, h), Image.Resampling.BILINEAR)

                # Atmospheric vignette & subtle scene HUD badge on first 1.2s
                ov = ImageDraw.Draw(frame_rgba, "RGBA")
                if cur_t < 1.4:
                    alpha = int(200 * (1.0 - max(0.0, (cur_t - 0.8) / 0.6)))
                    title_txt = f"SCENE {scene.get('scene_number', 1):02d} — {scene.get('location', '')}"
                    ov.rectangle([24, 24, min(w - 24, 24 + len(title_txt) * 8 + 36), 60], fill=(9, 9, 11, alpha), outline=(0, 240, 255, alpha))
                    ov.text((38, 36), title_txt, fill=(0, 240, 255, alpha), font=font)

                rgb_bytes = frame_rgba.convert("RGB").tobytes()
                proc.stdin.write(rgb_bytes)

                if progress_cb and f_idx % max(1, fps // 2) == 0:
                    progress_cb(progress_frac * 100.0)

            proc.stdin.close()
            ret = proc.wait(timeout=60)
            if ret != 0:
                err_fh.seek(0)
                stderr_out = err_fh.read()
                raise RuntimeError(f"FFmpeg failed encoding scene: {stderr_out[-400:]}")
        finally:
            if proc.poll() is None:
                proc.kill()
    stderr_log.unlink(missing_ok=True)

    return output_mp4
