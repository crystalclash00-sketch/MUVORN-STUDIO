"""Optional adapter for a locally running VoiceStudio speech server.

VoiceStudio stays installed and runs on the user's PC. MUVORN only calls its
OpenAI-compatible local HTTP API; model weights are never copied into this repo.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import requests


def _base_url() -> str:
    return os.getenv("MUVORN_VOICESTUDIO_URL", "http://127.0.0.1:3900").rstrip("/")


def _headers() -> dict[str, str]:
    token = os.getenv("MUVORN_VOICESTUDIO_API_KEY", "").strip()
    return {"Authorization": f"Bearer {token}"} if token else {}


def discover() -> dict[str, Any]:
    """Return connection status and available VoiceStudio voices, without secrets."""
    base = _base_url()
    try:
        response = requests.get(f"{base}/v1/audio/voices", headers=_headers(), timeout=2.0)
        response.raise_for_status()
        payload = response.json()
        voices = payload if isinstance(payload, list) else payload.get("voices", [])
        return {
            "ready": True,
            "base_url": base,
            "voices": voices if isinstance(voices, list) else [],
            "note": "Connected to local VoiceStudio. Keep VoiceStudio running while generating.",
            "license": "VoiceStudio app: AGPL-3.0; each model/voice has separate terms.",
            "offline": True,
        }
    except requests.RequestException as exc:
        return {
            "ready": False,
            "base_url": base,
            "voices": [],
            "note": f"VoiceStudio is not reachable ({exc.__class__.__name__}). Start it on this PC.",
            "license": "VoiceStudio app: AGPL-3.0; each model/voice has separate terms.",
            "offline": True,
        }


def synthesize(
    text: str,
    output_wav: Path,
    voice: str = "default",
    model: str = "tts-1",
    speed: float = 1.0,
    language: str = "English",
    emotion: str = "calm",
) -> None:
    """Generate WAV using VoiceStudio's documented OpenAI-compatible endpoint."""
    payload: dict[str, Any] = {
        "model": model or "tts-1",
        "voice": voice or "default",
        "input": text,
        "response_format": "wav",
        "speed": max(0.5, min(2.0, float(speed))),
    }
    normalized_language = (language or "").strip().lower()
    if normalized_language in {"bangla", "bengali"}:
        payload["language"] = "bn"
    elif normalized_language == "english":
        payload["language"] = "en"
    # Banglish is mixed-language text; omit the language hint so the selected
    # VoiceStudio engine can auto-detect rather than forcing one language.
    if emotion:
        payload["instructions"] = (
            f"Speak with a {emotion.strip()} tone and natural conversational delivery."
        )

    response = requests.post(
        f"{_base_url()}/v1/audio/speech",
        headers={**_headers(), "Content-Type": "application/json"},
        json=payload,
        timeout=(5, 180),
    )
    response.raise_for_status()
    if not response.content or len(response.content) < 128:
        raise RuntimeError("VoiceStudio returned an empty audio response.")
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    output_wav.write_bytes(response.content)
