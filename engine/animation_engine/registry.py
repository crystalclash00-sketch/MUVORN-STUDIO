"""Honest modular animation engine capability registry."""

from __future__ import annotations

import shutil
from typing import Any

from backend.config import FFMPEG_BIN
from engine.hardware_detector.detector import detect_hardware_profile


def get_animation_capabilities() -> list[dict[str, Any]]:
    """Return all modular animation backends with honest hardware & installation status."""
    hw = detect_hardware_profile()
    ram_gb = hw["memory"]["total_gb"]
    igpu = hw["integrated_amd_igpu"]
    comfy_up = hw["tools"]["comfyui"]["reachable"]
    blender_path = hw["tools"]["blender"]["path"] or shutil.which("blender")

    return [
        {
            "engine_id": "layered_2d_rig",
            "name": "MUVORN 2D Rigged Character Animator",
            "category": "character_animation",
            "description": (
                "True frame-by-frame 2D rigged character animation with audio-driven lip-sync, "
                "eye blinking, emotional expressions, breathing/head-bob, parallax style backgrounds, and camera cuts."
            ),
            "status": "ready" if FFMPEG_BIN else "missing_dependency",
            "installed": True,
            "requires_gpu": False,
            "amd_compatible": True,
            "offline": True,
            "license": "Built-in (Pillow + NumPy + OpenCV + FFmpeg)",
            "notes": "Runs reliably on AMD Ryzen 5 5600G CPU with full Character Bible consistency.",
        },
        {
            "engine_id": "motion_graphics",
            "name": "Programmatic Motion Graphics & Storyboard",
            "category": "programmatic_motion",
            "description": "Animated camera pans, zoom transitions, character portrait framing, and kinetic captions.",
            "status": "ready" if FFMPEG_BIN else "missing_dependency",
            "installed": True,
            "requires_gpu": False,
            "amd_compatible": True,
            "offline": True,
            "license": "Built-in (FFmpeg + Pillow)",
            "notes": "Explicitly labeled as programmatic motion graphics (not full character skeletal animation).",
        },
        {
            "engine_id": "comfyui_ip_adapter",
            "name": "ComfyUI / Stable Diffusion Reference Connector",
            "category": "image_to_scene",
            "description": "Optional local ComfyUI HTTP adapter supporting IP-Adapter character reference conditioning.",
            "status": "ready" if comfy_up else "not_running",
            "installed": comfy_up,
            "requires_gpu": True,
            "amd_compatible": True,
            "offline": True,
            "license": "External (GPL-3.0 / Apache-2.0 depending on model)",
            "notes": (
                "ComfyUI server is reachable." if comfy_up
                else "ComfyUI is not running at 127.0.0.1:8188. Note: on 7.3 GB RAM / 512 MB Radeon Vega iGPU, SDXL/AnimateDiff will exceed memory."
            ),
        },
        {
            "engine_id": "animatediff_svd",
            "name": "AnimateDiff / Stable Video Diffusion",
            "category": "image_to_video",
            "description": "Diffusion-based video generation.",
            "status": "hardware_unsupported" if (igpu or ram_gb < 12) else "not_installed",
            "installed": False,
            "requires_gpu": True,
            "amd_compatible": False,
            "offline": True,
            "license": "External",
            "notes": (
                f"Disabled by hardware guard: detected {ram_gb} GB RAM and integrated AMD Radeon Graphics (~512 MB VRAM). "
                "AnimateDiff/SVD requires 8-16 GB dedicated VRAM and 16-32 GB system RAM."
            ),
        },
        {
            "engine_id": "blender_3d",
            "name": "Blender 3D Headless Renderer",
            "category": "true_3d_animation",
            "description": "True 3D scene and character rendering via Blender CLI.",
            "status": "ready" if blender_path else "not_installed",
            "installed": bool(blender_path),
            "requires_gpu": False,
            "amd_compatible": True,
            "offline": True,
            "license": "GPL-3.0",
            "notes": f"Blender found at {blender_path}" if blender_path else "Install Blender (free, open-source) and add to PATH to enable 3D scene rendering.",
        },
    ]
