"""System health, hardware detection, and capability reporting endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from engine.animation_engine.registry import get_animation_capabilities
from engine.hardware_detector.detector import detect_hardware_profile
from engine.voice_engine.tts_manager import list_available_voices

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "product": "MUVORN STUDIO"}


@router.get("/hardware")
def hardware_report() -> dict:
    return detect_hardware_profile()


@router.get("/capabilities")
def capabilities_report() -> dict:
    return {
        "animation_engines": get_animation_capabilities(),
        "voice_engines": list_available_voices(),
        "hardware": detect_hardware_profile(),
    }
