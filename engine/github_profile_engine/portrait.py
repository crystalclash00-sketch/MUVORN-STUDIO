"""Local portrait cutout and animated dot-particle generator (Pillow + NumPy + SciPy)."""

from __future__ import annotations

import base64
import io
import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage


def hex_to_rgb(hex_color: str, fallback: tuple[int, int, int] = (167, 139, 250)) -> tuple[int, int, int]:
    h = (hex_color or "").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) == 6:
        try:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
        except ValueError:
            pass
    return fallback


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(
        max(0, min(255, int(rgb[0]))),
        max(0, min(255, int(rgb[1]))),
        max(0, min(255, int(rgb[2]))),
    )


def _segment_plain_background(rgb: np.ndarray) -> np.ndarray:
    """Cut subject from a plain/light background using border color sampling + flood fill + morphological cleanup."""
    h, w, _ = rgb.shape
    # Sample top, left, and right outer margins to estimate backdrop color
    border_samples = np.concatenate(
        [
            rgb[0:max(2, h // 20), :, :].reshape(-1, 3),
            rgb[:, 0:max(2, w // 20), :].reshape(-1, 3),
            rgb[:, w - max(2, w // 20):, :].reshape(-1, 3),
        ],
        axis=0,
    ).astype(np.float32)
    bg_color = np.median(border_samples, axis=0)
    spread = float(np.percentile(np.linalg.norm(border_samples - bg_color, axis=1), 85))
    thresh = max(24.0, min(68.0, spread * 1.45 + 18.0))

    dist = np.linalg.norm(rgb.astype(np.float32) - bg_color, axis=2)
    bg_candidate = dist <= thresh

    # Flood-fill only from image border edges so interior bright regions (eyes, shirt highlights) stay intact
    seed = np.zeros((h, w), dtype=bool)
    seed[0, :] = bg_candidate[0, :]
    seed[-1, :] = bg_candidate[-1, :]
    seed[:, 0] = bg_candidate[:, 0]
    seed[:, -1] = bg_candidate[:, -1]

    bg_mask = ndimage.binary_propagation(seed, mask=bg_candidate)
    fg_mask = ~bg_mask

    # Fallback: if background segmentation removed almost everything or nothing, keep central portrait oval
    fg_ratio = float(np.mean(fg_mask))
    if fg_ratio < 0.08 or fg_ratio > 0.96:
        yy, xx = np.ogrid[:h, :w]
        cx, cy = w * 0.5, h * 0.48
        rx, ry = w * 0.36, h * 0.44
        fg_mask = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) <= 1.0

    # Remove tiny specks, fill interior holes, smooth edges
    fg_mask = ndimage.binary_opening(fg_mask, iterations=2)
    fg_mask = ndimage.binary_fill_holes(fg_mask)
    fg_mask = ndimage.binary_closing(fg_mask, iterations=2)

    alpha = ndimage.gaussian_filter(fg_mask.astype(np.float32), sigma=1.6)
    alpha = np.clip((alpha - 0.15) / 0.7, 0.0, 1.0)
    return alpha


def _render_hex_dot_portrait(
    rgb: np.ndarray,
    alpha: np.ndarray,
    theme_rgb: tuple[int, int, int],
    out_w: int,
    out_h: int,
    step: int = 4,
    max_intro_dots: int = 7500,
    min_intro_dots: int = 3500,
) -> tuple[Image.Image, list[dict[str, Any]]]:
    """Redraw subject onto a hex grid of glowing dots coloured from photo + theme."""
    src_h, src_w, _ = rgb.shape
    canvas = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas, "RGBA")

    t_arr = np.array(theme_rgb, dtype=np.float32)
    row_step = max(2, int(round(step * 0.866)))

    # Subtle theme rim glow behind foreground mask
    mask_img = Image.fromarray((alpha * 255).astype(np.uint8), mode="L").resize((out_w, out_h), Image.Resampling.BILINEAR)
    rim = Image.new("RGBA", (out_w, out_h), theme_rgb + (0,))
    rim_alpha = mask_img.filter(ImageFilter.GaussianBlur(radius=10))
    rim_arr = np.array(rim, dtype=np.uint8)
    rim_arr[:, :, 3] = (np.array(rim_alpha, dtype=np.float32) * 0.42).astype(np.uint8)
    canvas.alpha_composite(Image.fromarray(rim_arr, mode="RGBA"))

    fg_points: list[tuple[float, float, float, str, float]] = []
    for row_idx, y in enumerate(range(step, out_h - step, row_step)):
        x_offset = (step // 2) if (row_idx % 2 == 1) else 0
        sy = min(src_h - 1, max(0, int(y * src_h / out_h)))
        for x in range(step + x_offset, out_w - step, step):
            sx = min(src_w - 1, max(0, int(x * src_w / out_w)))
            a = float(alpha[sy, sx])
            if a < 0.22:
                continue
            pix = rgb[sy, sx].astype(np.float32)
            lum = float((0.299 * pix[0] + 0.587 * pix[1] + 0.114 * pix[2]) / 255.0)
            # Blend original skin/hair tones with dreamy theme tint (preserve identity + add soft glow)
            blended = pix * 0.72 + t_arr * 0.28
            boost = 1.0 + (0.28 * lum)
            col = tuple(max(0, min(255, int(c * boost))) for c in blended)
            r = max(1.0, (step * 0.44) * (0.55 + 0.55 * lum) * a)
            dot_alpha = int(max(95, min(255, a * (170 + 85 * lum))))
            draw.ellipse([x - r, y - r, x + r, y + r], fill=col + (dot_alpha,))
            fg_points.append((float(x), float(y), float(r), rgb_to_hex(col), lum))

    # Soft bloom layer
    bloom = canvas.filter(ImageFilter.GaussianBlur(radius=3.5))
    final_img = Image.alpha_composite(bloom, canvas)

    # Sample 3,500-7,500 coarser dots for animated Hero SVG intro
    if len(fg_points) <= max_intro_dots:
        sampled = fg_points
    else:
        stride = max(1, len(fg_points) // max_intro_dots)
        sampled = fg_points[::stride][:max_intro_dots]

    # Ensure >= min_intro_dots if subject area was small by filling denser interior points
    if len(sampled) < min_intro_dots and fg_points:
        extra_needed = min_intro_dots - len(sampled)
        rng = np.random.default_rng(42)
        indices = rng.integers(0, len(fg_points), size=extra_needed)
        for idx in indices:
            px, py, pr, pcol, plum = fg_points[int(idx)]
            jx = float(px + rng.uniform(-1.8, 1.8))
            jy = float(py + rng.uniform(-1.8, 1.8))
            sampled.append((jx, jy, max(1.2, pr * 0.85), pcol, plum))

    intro_dots = [
        {
            "x": round(px, 1),
            "y": round(py, 1),
            "r": round(max(1.2, min(3.4, pr * 1.15)), 2),
            "c": pcol,
        }
        for (px, py, pr, pcol, _) in sampled
    ]
    return final_img, intro_dots


def _image_to_webp_data_uri(img: Image.Image, quality: int = 86) -> str:
    buf = io.BytesIO()
    img.save(buf, format="WEBP", quality=quality, method=6)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/webp;base64,{b64}"


def generate_portrait_assets(
    *,
    photo_path: Path | None,
    theme_color: str = "#A78BFA",
) -> dict[str, Any]:
    """Process a local portrait photo (or generate a neutral placeholder silhouette if omitted) into dot assets."""
    theme_rgb = hex_to_rgb(theme_color)
    out_w, out_h = 340, 390

    if photo_path and photo_path.exists():
        src = Image.open(photo_path).convert("RGB")
        # Fit preserving aspect ratio into centered 320x360 working grid
        src.thumbnail((320, 360), Image.Resampling.LANCZOS)
        rgb = np.array(src, dtype=np.uint8)
        alpha = _segment_plain_background(rgb)
        source_kind = "local_photo"
    else:
        # Clean neutral bust silhouette when user has not uploaded a photo yet
        placeholder = Image.new("RGB", (300, 340), (242, 240, 248))
        pd = ImageDraw.Draw(placeholder)
        pd.ellipse([90, 42, 210, 168], fill=(96, 86, 128))
        pd.rounded_rectangle([42, 178, 258, 338], radius=72, fill=(76, 68, 108))
        rgb = np.array(placeholder, dtype=np.uint8)
        alpha = _segment_plain_background(rgb)
        source_kind = "placeholder_silhouette"

    dot_portrait, intro_dots = _render_hex_dot_portrait(
        rgb,
        alpha,
        theme_rgb=theme_rgb,
        out_w=out_w,
        out_h=out_h,
        step=4,
        max_intro_dots=6200,
        min_intro_dots=3500,
    )

    # Upper-middle face crop for swinging lanyard ID card
    face_box = (int(out_w * 0.18), int(out_h * 0.04), int(out_w * 0.82), int(out_h * 0.62))
    face_crop = dot_portrait.crop(face_box).resize((150, 150), Image.Resampling.LANCZOS)

    return {
        "portrait_source": source_kind,
        "width": out_w,
        "height": out_h,
        "hero_webp_data_uri": _image_to_webp_data_uri(dot_portrait, quality=84),
        "face_webp_data_uri": _image_to_webp_data_uri(face_crop, quality=86),
        "intro_dots": intro_dots,
        "intro_dot_count": len(intro_dots),
    }
