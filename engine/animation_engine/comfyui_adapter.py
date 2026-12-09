"""Optional local ComfyUI adapter with character-reference IP-Adapter workflow payload."""

from __future__ import annotations

from typing import Any
import requests


def check_comfyui_status(base_url: str = "http://127.0.0.1:8188") -> dict[str, Any]:
    try:
        r = requests.get(f"{base_url.rstrip('/')}/system_stats", timeout=1.2)
        if r.status_code == 200:
            return {"reachable": True, "url": base_url, "stats": r.json()}
    except Exception as exc:
        return {"reachable": False, "url": base_url, "error": str(exc)}
    return {"reachable": False, "url": base_url, "error": "Unexpected status"}


def build_character_reference_workflow(
    *,
    prompt: str,
    negative_prompt: str,
    reference_image_name: str,
    width: int,
    height: int,
    seed: int = 42,
) -> dict[str, Any]:
    """Construct an illustrative ComfyUI IP-Adapter workflow payload for external local execution."""
    return {
        "meta": {
            "engine": "comfyui_ip_adapter",
            "reference_image": reference_image_name,
            "note": "Requires local ComfyUI with IPAdapterPlus and an SD1.5 DirectML/ONNX or ZLUDA checkpoint.",
        },
        "nodes": {
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "width": width,
            "height": height,
            "seed": seed,
            "ipadapter_weight": 0.78,
        },
    }
