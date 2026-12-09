"""2D layered rigged character renderer with audio-driven lip-sync, blinking, gestures, and style matching."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw

from backend.config import PROJECTS_DIR
from engine.character_manager.manager import _clothing_color, _hex_to_rgb, _shade


def compute_audio_rms_envelope(wav_path: Path | None, fps: int, total_frames: int) -> np.ndarray:
    """Compute normalized per-frame RMS speech energy [0..1] for lip-sync."""
    if not wav_path or not wav_path.exists():
        return np.zeros(total_frames, dtype=np.float32)
    try:
        y, sr = sf.read(str(wav_path), dtype="float32")
        if y.ndim > 1:
            y = np.mean(y, axis=1)
        samples_per_frame = max(1, int(sr / fps))
        env = np.zeros(total_frames, dtype=np.float32)
        for i in range(total_frames):
            s0 = i * samples_per_frame
            s1 = s0 + samples_per_frame
            if s0 >= len(y):
                break
            chunk = y[s0:s1]
            if len(chunk):
                env[i] = float(np.sqrt(np.mean(chunk ** 2)))
        max_v = float(np.max(env))
        if max_v > 1e-5:
            env = np.clip(env / (max_v * 0.65), 0.0, 1.0)
        return env
    except Exception:
        return np.zeros(total_frames, dtype=np.float32)


def _load_custom_sprite(project_id: str, rel_or_abs: str) -> Image.Image | None:
    if not rel_or_abs:
        return None
    p = Path(rel_or_abs)
    if not p.is_absolute():
        p = PROJECTS_DIR / project_id / rel_or_abs
    # Do not replace procedural rig with our own generated turnaround sheet; only use user-uploaded custom sprites
    if not p.exists():
        return None
    if "_v" in p.stem and p.parent.parent.name == "characters":
        return None
    try:
        return Image.open(p).convert("RGBA")
    except Exception:
        return None


def draw_animated_character(
    canvas: Image.Image,
    character: dict[str, Any],
    *,
    cx: int,
    base_y: int,
    scale: float,
    style_id: str,
    frame_idx: int,
    fps: int,
    mouth_open: float = 0.0,
    is_speaking: bool = False,
    emotion: str = "calm",
    facing: int = 1,
) -> None:
    """Render an animated rigged character onto an RGBA canvas."""
    draw = ImageDraw.Draw(canvas, "RGBA")
    t = frame_idx / max(1, fps)

    try:
        h_prop = float(character.get("height_proportions") or 1.0)
    except Exception:
        h_prop = 1.0
    scale = scale * max(0.75, min(1.3, h_prop))

    # Breathing & speaking motion
    breath_y = math.sin(t * 2.4 + hash(character.get("character_id", "")) % 7) * 3.0 * scale
    speak_bob = math.sin(t * 11.0) * (3.5 * mouth_open * scale) if is_speaking else 0.0
    arm_swing = math.sin(t * 5.2) * (12.0 if is_speaking else 2.5) * scale
    cy_shift = int(breath_y - speak_bob)

    # Check for user-uploaded custom reference sprite
    custom_img = _load_custom_sprite(character["project_id"], character.get("front_view") or character.get("face_reference") or "")
    if custom_img is not None:
        target_h = int(340 * scale)
        aspect = custom_img.width / max(1, custom_img.height)
        target_w = max(40, int(target_h * aspect))
        resized = custom_img.resize((target_w, target_h), Image.Resampling.LANCZOS)
        px = cx - target_w // 2
        py = base_y - target_h + cy_shift
        if is_speaking:
            draw.ellipse(
                [px - 8, py - 8, px + target_w + 8, py + target_h + 8],
                outline=(0, 240, 255, int(110 + 100 * mouth_open)),
                width=max(2, int(3 * scale)),
            )
        canvas.alpha_composite(resized, (px, py))
        return

    skin = _hex_to_rgb(character.get("skin_tone", "#F1C7A8"), (241, 199, 168))
    skin_shadow = _shade(skin, 0.84)
    hair = _hex_to_rgb(character.get("hair_color", "#2A1F1D"), (42, 31, 29))
    hair_hi = _shade(hair, 1.3)
    eyes = _hex_to_rgb(character.get("eye_color", "#38BDF8"), (56, 189, 248))
    outfit = _clothing_color(
        f"{character.get('clothing', '')} {character.get('outfit_specs', '')}",
        character.get("character_id", character.get("name", "char")),
    )
    outfit_dark = _shade(outfit, 0.72)
    outline = (14, 16, 24, 255)

    is_blocky = "roblox" in style_id.lower()
    is_anime = "anime" in style_id.lower()
    is_comic = "comic" in style_id.lower()
    stroke_w = max(2, int(3 * scale)) if (is_comic or "2d" in style_id.lower()) else max(1, int(2 * scale))

    # Ground shadow
    sh_w = int(64 * scale)
    draw.ellipse([cx - sh_w, base_y - int(10 * scale), cx + sh_w, base_y + int(12 * scale)], fill=(0, 0, 0, 110))

    # Proportions from bottom base_y upward
    leg_h = int(124 * scale)
    torso_h = int(122 * scale)
    torso_w = int(86 * scale)
    head_r = int(44 * scale)

    hip_y = base_y - leg_h + cy_shift // 2
    shoulder_y = hip_y - torso_h
    head_y = shoulder_y - head_r - int(16 * scale) + cy_shift

    # Legs
    leg_w = int(30 * scale)
    for side in (-1, 1):
        lx = cx + side * int(20 * scale) - leg_w // 2
        draw.rounded_rectangle([lx, hip_y - 4, lx + leg_w, base_y - 6], radius=int(8 * scale), fill=(32, 38, 54, 255), outline=outline, width=stroke_w)
        draw.rounded_rectangle([lx - 2, base_y - int(16 * scale), lx + leg_w + 4, base_y + 2], radius=int(6 * scale), fill=(20, 22, 30, 255), outline=outline, width=stroke_w)

    # Back hair for long hair styles
    hair_style_low = (character.get("hair_style") or "").lower()
    if any(k in hair_style_low for k in ("long", "wavy", "ponytail", "braid")):
        draw.rounded_rectangle(
            [cx - int(head_r * 1.18), head_y - int(head_r * 0.9), cx + int(head_r * 1.18), head_y + int(head_r * 1.3)],
            radius=int(head_r * 0.55),
            fill=hair + (255,),
            outline=outline,
            width=stroke_w,
        )

    # Torso
    if is_blocky:
        draw.rectangle([cx - torso_w // 2, shoulder_y, cx + torso_w // 2, hip_y], fill=outfit + (255,), outline=outline, width=stroke_w)
    else:
        draw.rounded_rectangle(
            [cx - torso_w // 2, shoulder_y, cx + torso_w // 2, hip_y],
            radius=int(18 * scale),
            fill=outfit + (255,),
            outline=outline,
            width=stroke_w,
        )
    # Jacket collar
    draw.polygon(
        [(cx - int(18 * scale), shoulder_y), (cx, shoulder_y + int(28 * scale)), (cx + int(18 * scale), shoulder_y)],
        fill=outfit_dark + (255,),
        outline=outline,
    )

    # Animated arms
    arm_w = int(22 * scale)
    arm_h = int(106 * scale)
    for side in (-1, 1):
        ax = cx + side * (torso_w // 2 + int(4 * scale)) - arm_w // 2
        ay_off = int(arm_swing * side * (1.2 if is_speaking else 0.3))
        draw.rounded_rectangle(
            [ax, shoulder_y + 4, ax + arm_w, shoulder_y + arm_h + ay_off],
            radius=int(10 * scale),
            fill=outfit_dark + (255,),
            outline=outline,
            width=stroke_w,
        )
        draw.ellipse(
            [ax + 1, shoulder_y + arm_h + ay_off - int(12 * scale), ax + arm_w - 1, shoulder_y + arm_h + ay_off + int(10 * scale)],
            fill=skin + (255,),
            outline=outline,
            width=stroke_w,
        )

    # Neck
    neck_w = int(20 * scale)
    draw.rectangle(
        [cx - neck_w // 2, head_y + head_r - 6, cx + neck_w // 2, shoulder_y + 6],
        fill=skin_shadow + (255,),
        outline=outline,
        width=stroke_w,
    )

    # Head
    if is_blocky:
        draw.rounded_rectangle(
            [cx - head_r, head_y - head_r, cx + head_r, head_y + head_r],
            radius=int(12 * scale),
            fill=skin + (255,),
            outline=outline,
            width=stroke_w,
        )
    else:
        draw.ellipse(
            [cx - head_r, head_y - head_r, cx + head_r, head_y + head_r],
            fill=skin + (255,),
            outline=outline,
            width=stroke_w,
        )

    # Subtle 3D rim light on face
    if "3d" in style_id.lower() or "fantasy" in style_id.lower():
        draw.arc(
            [cx - head_r + 3, head_y - head_r + 3, cx + head_r - 3, head_y + head_r - 3],
            start=210,
            end=320,
            fill=(255, 255, 255, 85),
            width=max(2, int(3 * scale)),
        )

    # Blinking schedule (blink every ~3.4 seconds)
    blink_phase = (t + (abs(hash(character.get("character_id", ""))) % 5) * 0.7) % 3.6
    is_blinking = 3.42 <= blink_phase <= 3.56

    eye_x_shift = int(4 * facing * scale)
    eye_y = head_y - int(head_r * 0.05)
    eye_h = int(head_r * (0.33 if is_anime else 0.24))
    eye_w = int(head_r * (0.28 if is_anime else 0.22))

    emo_low = (emotion or "calm").lower()
    for side in (-1, 1):
        ex = cx + eye_x_shift + side * int(head_r * 0.36)
        if is_blinking:
            draw.line([(ex - eye_w // 2, eye_y), (ex + eye_w // 2, eye_y)], fill=outline, width=max(2, int(3 * scale)))
        else:
            draw.ellipse([ex - eye_w // 2, eye_y - eye_h // 2, ex + eye_w // 2, eye_y + eye_h // 2], fill=(248, 250, 252, 255), outline=outline, width=1)
            ir = max(3, int(eye_w * 0.42))
            draw.ellipse([ex - ir + facing, eye_y - ir, ex + ir + facing, eye_y + ir], fill=eyes + (255,))
            pr = max(2, int(ir * 0.48))
            draw.ellipse([ex - pr + facing, eye_y - pr, ex + pr + facing, eye_y + pr], fill=(15, 23, 42, 255))
            draw.ellipse([ex - ir + 2, eye_y - ir + 2, ex - ir + 6, eye_y - ir + 6], fill=(255, 255, 255, 255))

        # Emotional eyebrows
        brow_y = eye_y - eye_h // 2 - int(7 * scale)
        tilt = 0
        if emo_low in ("angry", "serious", "determined"):
            tilt = -int(5 * scale) * side
        elif emo_low in ("sad", "mysterious"):
            tilt = int(4 * scale) * side
        elif emo_low in ("happy", "excited", "surprised"):
            brow_y -= int(3 * scale)
        draw.line([(ex - eye_w // 2, brow_y - tilt), (ex + eye_w // 2, brow_y + tilt)], fill=hair + (255,), width=max(2, int(3 * scale)))

    # Lip-synced animated mouth
    mx = cx + eye_x_shift
    my = head_y + int(head_r * 0.46)
    mw = int(head_r * 0.28)
    if mouth_open > 0.12:
        mh = max(3, int(head_r * 0.28 * mouth_open))
        draw.ellipse([mx - mw, my - mh // 2, mx + mw, my + mh], fill=(92, 24, 38, 255), outline=outline, width=max(1, int(2 * scale)))
        # Upper teeth highlight when wide open
        if mouth_open > 0.45:
            draw.rectangle([mx - mw // 2, my - mh // 2 + 1, mx + mw // 2, my - mh // 2 + max(2, mh // 4)], fill=(248, 250, 252, 255))
    else:
        if emo_low in ("happy", "excited"):
            draw.arc([mx - mw, my - int(6 * scale), mx + mw, my + int(10 * scale)], start=10, end=170, fill=(130, 48, 56, 255), width=max(2, int(2.5 * scale)))
        elif emo_low == "sad":
            draw.arc([mx - mw, my, mx + mw, my + int(12 * scale)], start=190, end=350, fill=outline, width=max(2, int(2.5 * scale)))
        else:
            draw.line([(mx - mw // 2, my + 2), (mx + mw // 2, my + 2)], fill=outline, width=max(2, int(2.5 * scale)))

    # Hair cap & bangs
    draw.pieslice(
        [cx - int(head_r * 1.08), head_y - int(head_r * 1.12), cx + int(head_r * 1.08), head_y + int(head_r * 0.58)],
        start=180,
        end=360,
        fill=hair + (255,),
        outline=outline,
        width=stroke_w,
    )
    draw.arc(
        [cx - int(head_r * 0.75), head_y - int(head_r * 0.95), cx + int(head_r * 0.75), head_y - int(head_r * 0.2)],
        start=210,
        end=330,
        fill=hair_hi + (180,),
        width=max(2, int(3 * scale)),
    )
    if any(k in hair_style_low for k in ("spiky", "tousled", "short", "messy")):
        for offset in (-0.65, -0.22, 0.18, 0.55):
            bx = cx + int(head_r * offset)
            draw.polygon(
                [(bx - int(9 * scale), head_y - int(head_r * 0.45)), (bx, head_y - int(head_r * 0.16)), (bx + int(11 * scale), head_y - int(head_r * 0.5))],
                fill=hair + (255,),
            )

    # Accessories (glasses / scarf)
    acc_low = (character.get("accessories") or "").lower()
    if "glasses" in acc_low:
        for side in (-1, 1):
            ex = cx + eye_x_shift + side * int(head_r * 0.36)
            r = int(head_r * 0.26)
            draw.ellipse([ex - r, eye_y - r, ex + r, eye_y + r], outline=(0, 240, 255, 255), width=max(2, int(2 * scale)))
        draw.line([(cx + eye_x_shift - int(head_r * 0.1), eye_y), (cx + eye_x_shift + int(head_r * 0.1), eye_y)], fill=(0, 240, 255, 255), width=2)
    if "scarf" in acc_low:
        draw.rounded_rectangle(
            [cx - int(32 * scale), shoulder_y - int(6 * scale), cx + int(32 * scale), shoulder_y + int(18 * scale)],
            radius=int(8 * scale),
            fill=(157, 78, 221, 255),
            outline=outline,
            width=stroke_w,
        )
