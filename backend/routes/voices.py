"""Voice Studio routes: profiles, auditioning, and local TTS engines."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.config import ASSETS_DIR, get_project_dir
from backend.database import db_session, new_id, utc_now
from engine.voice_engine.tts_manager import list_available_voices, synthesize_speech

router = APIRouter(prefix="/api", tags=["voices"])


class VoiceProfileUpdate(BaseModel):
    voice_type: str = "Microsoft David Desktop"
    backend: str = "sapi5"
    model_name: str = ""
    pitch: float = Field(1.0, ge=0.65, le=1.5)
    speed: float = Field(1.0, ge=0.65, le=1.5)
    emotion: str = "calm"
    speaking_style: str = "Natural"
    language: str = "English"
    pronunciation: dict[str, str] = Field(default_factory=dict)


class VoiceAuditionRequest(BaseModel):
    project_id: str | None = None
    character_id: str | None = None
    text: str = Field(..., min_length=1, max_length=600)
    backend: str = "sapi5"
    voice_type: str = "Microsoft David Desktop"
    model_name: str = ""
    pitch: float = 1.0
    speed: float = 1.0
    emotion: str = "calm"
    language: str = "English"
    pronunciation: dict[str, str] = Field(default_factory=dict)


def _row_to_voice(row: Any) -> dict[str, Any]:
    d = dict(row)
    d["pronunciation"] = json.loads(d.pop("pronunciation_json") or "{}")
    return d


@router.get("/voices/engines")
def voice_engines() -> dict[str, Any]:
    return list_available_voices()


@router.get("/projects/{project_id}/voices")
def list_project_voices(project_id: str) -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT vp.*, c.name AS character_name
            FROM voice_profiles vp
            LEFT JOIN characters c ON vp.character_id = c.character_id
            WHERE vp.project_id = ?
            ORDER BY vp.created_at ASC
            """,
            (project_id,),
        ).fetchall()
        return [_row_to_voice(r) for r in rows]


@router.put("/characters/{character_id}/voice")
def upsert_character_voice(character_id: str, payload: VoiceProfileUpdate) -> dict[str, Any]:
    now = utc_now()
    with db_session() as conn:
        ch = conn.execute("SELECT project_id FROM characters WHERE character_id = ?", (character_id,)).fetchone()
        if not ch:
            raise HTTPException(status_code=404, detail="Character not found")
        project_id = ch["project_id"]
        existing = conn.execute("SELECT voice_id FROM voice_profiles WHERE character_id = ?", (character_id,)).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE voice_profiles SET
                    voice_type = ?, backend = ?, model_name = ?, pitch = ?, speed = ?,
                    emotion = ?, speaking_style = ?, language = ?, pronunciation_json = ?, updated_at = ?
                WHERE character_id = ?
                """,
                (
                    payload.voice_type, payload.backend, payload.model_name,
                    payload.pitch, payload.speed, payload.emotion, payload.speaking_style,
                    payload.language, json.dumps(payload.pronunciation), now, character_id,
                ),
            )
        else:
            conn.execute(
                """
                INSERT INTO voice_profiles (
                    voice_id, project_id, character_id, voice_type, backend, model_name,
                    pitch, speed, emotion, speaking_style, language, pronunciation_json,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_id("voice"), project_id, character_id, payload.voice_type,
                    payload.backend, payload.model_name, payload.pitch, payload.speed,
                    payload.emotion, payload.speaking_style, payload.language,
                    json.dumps(payload.pronunciation), now, now,
                ),
            )
        row = conn.execute("SELECT * FROM voice_profiles WHERE character_id = ?", (character_id,)).fetchone()
        return _row_to_voice(row)


@router.post("/voices/audition")
def audition_voice(payload: VoiceAuditionRequest) -> dict[str, Any]:
    fname = f"audition_{new_id('aud')}.wav"
    if payload.project_id:
        proj_dir = get_project_dir(payload.project_id)
        out_wav = proj_dir / "audio" / fname
        media_url = f"/media/projects/{payload.project_id}/audio/{fname}"
    else:
        aud_dir = ASSETS_DIR / "auditions"
        aud_dir.mkdir(parents=True, exist_ok=True)
        out_wav = aud_dir / fname
        media_url = f"/media/assets/auditions/{fname}"

    res = synthesize_speech(
        text=payload.text,
        output_wav=out_wav,
        backend=payload.backend,
        voice_type=payload.voice_type,
        model_name=payload.model_name,
        pitch=payload.pitch,
        speed=payload.speed,
        emotion=payload.emotion,
        language=payload.language,
        pronunciation=payload.pronunciation,
    )
    if payload.character_id and payload.project_id:
        with db_session() as conn:
            conn.execute(
                "UPDATE voice_profiles SET sample_audio_path = ?, updated_at = ? WHERE character_id = ?",
                (f"audio/{fname}", utc_now(), payload.character_id),
            )
    return {**res, "media_url": media_url}
