"""Character Bible consistency manager and local procedural reference generator."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from backend.config import get_project_dir


def _hex_to_rgb(hex_color: str, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    try:
        h = hex_color.strip().lstrip("#")
        if len(h) == 6:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except Exception:
        pass
    return fallback


def _shade(rgb: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(c * factor))) for c in rgb)  # type: ignore[return-value]


def _clothing_color(clothing_desc: str, seed_text: str) -> tuple[int, int, int]:
    low = (clothing_desc or "").lower()
    palette = {
        "red": (190, 48, 62),
        "crimson": (168, 32, 54),
        "blue": (46, 108, 204),
        "navy": (32, 56, 112),
        "cyan": (0, 188, 212),
        "purple": (132, 68, 206),
        "violet": (124, 58, 237),
        "green": (40, 152, 92),
        "emerald": (16, 165, 118),
        "yellow": (224, 178, 42),
        "gold": (212, 162, 48),
        "orange": (222, 114, 42),
        "black": (34, 36, 46),
        "dark": (42, 46, 58),
        "white": (224, 228, 236),
        "brown": (122, 82, 54),
        "coat": (62, 74, 102),
        "jacket": (56, 86, 138),
        "cloak": (84, 52, 128),
    }
    for k, col in palette.items():
        if k in low:
            return col
    digest = hashlib.sha256(seed_text.encode("utf-8")).digest()
    return (70 + digest[0] % 130, 80 + digest[1] % 130, 100 + digest[2] % 130)


def _draw_stylized_character_view(
    draw: ImageDraw.ImageDraw,
    cx: int,
    top_y: int,
    scale: float,
    view: str,
    character: dict[str, Any],
    style_id: str,
) -> None:
    """Draw a clean stylized character silhouette in front, side, back, or face portrait view."""
    skin = _hex_to_rgb(character.get("skin_tone", "#F1C7A8"), (241, 199, 168))
    skin_shadow = _shade(skin, 0.84)
    hair = _hex_to_rgb(character.get("hair_color", "#2A1F1D"), (42, 31, 29))
    hair_hi = _shade(hair, 1.28)
    eyes = _hex_to_rgb(character.get("eye_color", "#38BDF8"), (56, 189, 248))
    outfit_col = _clothing_color(
        f"{character.get('clothing', '')} {character.get('outfit_specs', '')}",
        character.get("character_id", character.get("name", "char")),
    )
    outfit_dark = _shade(outfit_col, 0.72)
    outline = (16, 18, 26)
    is_blocky = "roblox" in style_id.lower()
    is_anime = "anime" in style_id.lower()
    is_comic = "comic" in style_id.lower()
    stroke_w = max(2, int(3 * scale)) if (is_comic or "2d" in style_id.lower()) else max(1, int(2 * scale))

    head_r = int(42 * scale)
    head_y = top_y + head_r + int(12 * scale)

    if view == "face":
        head_r = int(84 * scale)
        head_y = top_y + int(120 * scale)

    # Neck & Torso
    if view != "face":
        neck_w = int(20 * scale)
        draw.rectangle(
            [cx - neck_w // 2, head_y + head_r - 4, cx + neck_w // 2, head_y + head_r + int(22 * scale)],
            fill=skin_shadow,
            outline=outline,
            width=stroke_w,
        )
        torso_w = int((44 if view == "side" else 88) * scale)
        torso_h = int(128 * scale)
        ty1 = head_y + head_r + int(18 * scale)
        ty2 = ty1 + torso_h
        if is_blocky:
            draw.rectangle([cx - torso_w // 2, ty1, cx + torso_w // 2, ty2], fill=outfit_col, outline=outline, width=stroke_w)
        else:
            draw.rounded_rectangle(
                [cx - torso_w // 2, ty1, cx + torso_w // 2, ty2],
                radius=int(16 * scale),
                fill=outfit_col,
                outline=outline,
                width=stroke_w,
            )
        # Collar / lapel detail
        if view == "front":
            draw.polygon(
                [(cx - int(18 * scale), ty1), (cx, ty1 + int(28 * scale)), (cx + int(18 * scale), ty1)],
                fill=outfit_dark,
                outline=outline,
            )

        # Arms
        arm_w = int(22 * scale)
        arm_h = int(112 * scale)
        if view in ("front", "back"):
            for side in (-1, 1):
                ax1 = cx + side * (torso_w // 2 + int(4 * scale)) - (arm_w // 2)
                draw.rounded_rectangle(
                    [ax1, ty1 + 4, ax1 + arm_w, ty1 + arm_h],
                    radius=int(10 * scale),
                    fill=outfit_dark,
                    outline=outline,
                    width=stroke_w,
                )
                draw.ellipse(
                    [ax1 + 2, ty1 + arm_h - int(12 * scale), ax1 + arm_w - 2, ty1 + arm_h + int(10 * scale)],
                    fill=skin,
                    outline=outline,
                    width=stroke_w,
                )
        else:
            ax1 = cx - arm_w // 2
            draw.rounded_rectangle(
                [ax1, ty1 + 8, ax1 + arm_w, ty1 + arm_h],
                radius=int(10 * scale),
                fill=outfit_dark,
                outline=outline,
                width=stroke_w,
            )

        # Legs
        pants_col = (34, 40, 56)
        leg_h = int(132 * scale)
        if view in ("front", "back"):
            leg_w = int(32 * scale)
            for side in (-1, 1):
                lx = cx + side * int(20 * scale) - leg_w // 2
                draw.rounded_rectangle(
                    [lx, ty2 - 4, lx + leg_w, ty2 + leg_h],
                    radius=int(8 * scale),
                    fill=pants_col,
                    outline=outline,
                    width=stroke_w,
                )
                draw.rounded_rectangle(
                    [lx - 2, ty2 + leg_h - int(14 * scale), lx + leg_w + 4, ty2 + leg_h + int(8 * scale)],
                    radius=int(6 * scale),
                    fill=(24, 24, 30),
                    outline=outline,
                    width=stroke_w,
                )
        else:
            leg_w = int(34 * scale)
            draw.rounded_rectangle(
                [cx - leg_w // 2, ty2 - 4, cx + leg_w // 2, ty2 + leg_h],
                radius=int(8 * scale),
                fill=pants_col,
                outline=outline,
                width=stroke_w,
            )
            draw.rounded_rectangle(
                [cx - leg_w // 2, ty2 + leg_h - int(14 * scale), cx + leg_w // 2 + int(12 * scale), ty2 + leg_h + int(8 * scale)],
                radius=int(6 * scale),
                fill=(24, 24, 30),
                outline=outline,
                width=stroke_w,
            )
    else:
        # Face view shoulders
        draw.rounded_rectangle(
            [cx - int(110 * scale), head_y + head_r + int(12 * scale), cx + int(110 * scale), head_y + head_r + int(120 * scale)],
            radius=int(32 * scale),
            fill=outfit_col,
            outline=outline,
            width=stroke_w,
        )
        draw.rectangle(
            [cx - int(22 * scale), head_y + head_r - 8, cx + int(22 * scale), head_y + head_r + int(28 * scale)],
            fill=skin_shadow,
            outline=outline,
            width=stroke_w,
        )

    # Back hair volume
    hair_style_low = (character.get("hair_style") or "").lower()
    if view == "back" or "long" in hair_style_low or "ponytail" in hair_style_low:
        draw.rounded_rectangle(
            [cx - int(head_r * 1.15), head_y - int(head_r * 1.05), cx + int(head_r * 1.15), head_y + int(head_r * 1.2)],
            radius=int(head_r * 0.6),
            fill=hair,
            outline=outline,
            width=stroke_w,
        )

    # Head shape
    if is_blocky:
        draw.rounded_rectangle(
            [cx - head_r, head_y - head_r, cx + head_r, head_y + head_r],
            radius=int(12 * scale),
            fill=skin,
            outline=outline,
            width=stroke_w,
        )
    else:
        draw.ellipse(
            [cx - head_r, head_y - head_r, cx + head_r, head_y + head_r],
            fill=skin,
            outline=outline,
            width=stroke_w,
        )

    # Facial features (not drawn on back view)
    if view == "back":
        draw.ellipse(
            [cx - int(head_r * 1.08), head_y - int(head_r * 1.08), cx + int(head_r * 1.08), head_y + int(head_r * 0.95)],
            fill=hair,
            outline=outline,
            width=stroke_w,
        )
        draw.arc(
            [cx - int(head_r * 0.7), head_y - int(head_r * 0.7), cx + int(head_r * 0.7), head_y + int(head_r * 0.3)],
            start=200,
            end=340,
            fill=hair_hi,
            width=max(2, int(3 * scale)),
        )
    else:
        eye_y = head_y - int(head_r * 0.05)
        eye_h = int(head_r * (0.34 if is_anime else 0.24))
        eye_w = int(head_r * (0.28 if is_anime else 0.22))
        if view == "side":
            ex = cx + int(head_r * 0.34)
            draw.ellipse([ex - eye_w // 2, eye_y - eye_h // 2, ex + eye_w // 2, eye_y + eye_h // 2], fill=(248, 250, 252), outline=outline, width=1)
            draw.ellipse([ex - eye_w // 4, eye_y - eye_h // 3, ex + eye_w // 3, eye_y + eye_h // 3], fill=eyes)
            draw.ellipse([ex - 1, eye_y - 2, ex + 3, eye_y + 2], fill=(255, 255, 255))
            # Nose & mouth on side profile
            draw.line([(cx + head_r - 2, head_y), (cx + head_r + int(8 * scale), head_y + int(8 * scale)), (cx + head_r - 2, head_y + int(14 * scale))], fill=outline, width=stroke_w)
            draw.arc([cx + int(head_r * 0.2), head_y + int(head_r * 0.3), cx + int(head_r * 0.8), head_y + int(head_r * 0.55)], start=0, end=150, fill=outline, width=stroke_w)
        else:
            for side in (-1, 1):
                ex = cx + side * int(head_r * 0.38)
                draw.ellipse([ex - eye_w // 2, eye_y - eye_h // 2, ex + eye_w // 2, eye_y + eye_h // 2], fill=(248, 250, 252), outline=outline, width=1)
                ir = max(3, int(eye_w * 0.42))
                draw.ellipse([ex - ir, eye_y - ir, ex + ir, eye_y + ir], fill=eyes)
                pr = max(2, int(ir * 0.48))
                draw.ellipse([ex - pr, eye_y - pr, ex + pr, eye_y + pr], fill=(15, 23, 42))
                draw.ellipse([ex - ir + 2, eye_y - ir + 2, ex - ir + 6, eye_y - ir + 6], fill=(255, 255, 255))
                # Eyebrow
                draw.line(
                    [(ex - eye_w // 2, eye_y - eye_h // 2 - int(6 * scale)), (ex + eye_w // 2, eye_y - eye_h // 2 - int(8 * scale))],
                    fill=hair,
                    width=max(2, int(3 * scale)),
                )
            # Nose & smile
            draw.line([(cx, head_y + int(head_r * 0.14)), (cx + 2, head_y + int(head_r * 0.28))], fill=skin_shadow, width=max(1, int(2 * scale)))
            draw.arc(
                [cx - int(head_r * 0.24), head_y + int(head_r * 0.35), cx + int(head_r * 0.24), head_y + int(head_r * 0.58)],
                start=15,
                end=165,
                fill=(130, 58, 62),
                width=max(2, int(2.5 * scale)),
            )

        # Hair cap & bangs
        draw.pieslice(
            [cx - int(head_r * 1.08), head_y - int(head_r * 1.12), cx + int(head_r * 1.08), head_y + int(head_r * 0.6)],
            start=180,
            end=360,
            fill=hair,
            outline=outline,
            width=stroke_w,
        )
        if "spiky" in hair_style_low or "tousled" in hair_style_low or "short" in hair_style_low:
            for offset in (-0.65, -0.25, 0.15, 0.55):
                bx = cx + int(head_r * offset)
                draw.polygon(
                    [(bx - int(10 * scale), head_y - int(head_r * 0.45)), (bx, head_y - int(head_r * 0.18)), (bx + int(12 * scale), head_y - int(head_r * 0.52))],
                    fill=hair,
                )

    # Accessories badge (glasses, scarf, hat, satchel)
    acc_low = (character.get("accessories") or "").lower()
    if "glasses" in acc_low and view != "back":
        ey = head_y - int(head_r * 0.05)
        if view == "front" or view == "face":
            for side in (-1, 1):
                ex = cx + side * int(head_r * 0.38)
                r = int(head_r * 0.26)
                draw.ellipse([ex - r, ey - r, ex + r, ey + r], outline=(0, 240, 255), width=max(2, int(2 * scale)))
            draw.line([(cx - int(head_r * 0.12), ey), (cx + int(head_r * 0.12), ey)], fill=(0, 240, 255), width=2)


def generate_character_reference_assets(character: dict[str, Any], style_id: str) -> dict[str, str]:
    """Generate consistent local Front, Side, Back, and Face reference PNGs for a Character Bible."""
    project_id = character["project_id"]
    char_id = character["character_id"]
    proj_dir = get_project_dir(project_id)
    char_dir = proj_dir / "characters" / char_id
    char_dir.mkdir(parents=True, exist_ok=True)

    font = ImageFont.load_default()
    generated: dict[str, str] = {}

    views = {
        "face_reference": ("face", (512, 512)),
        "front_view": ("front", (512, 768)),
        "side_view": ("side", (512, 768)),
        "back_view": ("back", (512, 768)),
    }

    for field, (mode, size) in views.items():
        img = Image.new("RGBA", size, (14, 14, 20, 255))
        draw = ImageDraw.Draw(img)
        w, h = size
        # Subtle studio grid
        for gx in range(0, w, 32):
            draw.line([(gx, 0), (gx, h)], fill=(26, 26, 36, 255), width=1)
        for gy in range(0, h, 32):
            draw.line([(0, gy), (w, gy)], fill=(26, 26, 36, 255), width=1)

        # Neon border accent
        draw.rectangle([8, 8, w - 9, h - 9], outline=(0, 240, 255, 110), width=2)
        _draw_stylized_character_view(
            draw,
            cx=w // 2,
            top_y=70 if mode != "face" else 90,
            scale=1.25 if mode != "face" else 1.15,
            view=mode,
            character=character,
            style_id=style_id,
        )
        label = f"{character.get('name', 'Character').upper()} | {mode.upper()} | v{character.get('version', 1)}"
        draw.rectangle([16, h - 44, w - 16, h - 16], fill=(9, 9, 11, 220), outline=(157, 78, 221, 180))
        draw.text((28, h - 36), label, fill=(0, 240, 255, 255), font=font)

        out_path = char_dir / f"{mode}_v{character.get('version', 1)}.png"
        img.save(out_path, "PNG")
        rel = out_path.relative_to(proj_dir).as_posix()
        generated[field] = rel

    # Body reference points to front_view by default if unset
    generated["body_reference"] = generated["front_view"]
    return generated
