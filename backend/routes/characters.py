"""Character Studio & Character Bible routes with consistency locking & version history."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from backend.config import get_project_dir
from backend.database import db_session, new_id, utc_now
from engine.character_manager.manager import generate_character_reference_assets

router = APIRouter(prefix="/api", tags=["characters"])

APPEARANCE_FIELDS = {
    "description", "age_category", "hair_style", "hair_color", "eye_color", "skin_tone",
    "outfit_specs", "clothing", "accessories", "height_proportions", "body_proportions",
    "face_reference", "body_reference", "front_view", "side_view", "back_view",
}


class CharacterCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = ""
    age_category: str = "Young Adult"
    personality: str = ""
    hair_style: str = "Medium tousled"
    hair_color: str = "#2A1F1D"
    eye_color: str = "#38BDF8"
    skin_tone: str = "#F1C7A8"
    outfit_specs: str = ""
    clothing: str = "Casual jacket and trousers"
    accessories: str = ""
    height_proportions: str = "1.0"
    body_proportions: str = "Balanced"
    default_expressions: str = "neutral, happy, surprised, determined"
    speaking_style: str = "Natural conversational"
    dialogue_preferences: str = ""
    character_settings: dict[str, Any] = Field(default_factory=dict)
    auto_generate_references: bool = True


class CharacterUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    age_category: str | None = None
    personality: str | None = None
    hair_style: str | None = None
    hair_color: str | None = None
    eye_color: str | None = None
    skin_tone: str | None = None
    outfit_specs: str | None = None
    clothing: str | None = None
    accessories: str | None = None
    height_proportions: str | None = None
    body_proportions: str | None = None
    default_expressions: str | None = None
    speaking_style: str | None = None
    dialogue_preferences: str | None = None
    character_settings: dict[str, Any] | None = None
    allow_locked_override: bool = False
    change_note: str = "Intentional character update"


class LockPayload(BaseModel):
    is_locked: bool


def _row_to_char(row: Any) -> dict[str, Any]:
    d = dict(row)
    d["character_settings"] = json.loads(d.pop("character_settings_json") or "{}")
    return d


def _record_version(conn: Any, char_dict: dict[str, Any], note: str) -> None:
    conn.execute(
        """
        INSERT INTO character_versions (version_id, character_id, project_id, version_number, change_note, snapshot_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            new_id("cver"),
            char_dict["character_id"],
            char_dict["project_id"],
            char_dict["version"],
            note,
            json.dumps(char_dict),
            utc_now(),
        ),
    )


@router.get("/projects/{project_id}/characters")
def list_project_characters(project_id: str) -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM characters WHERE project_id = ? ORDER BY created_at ASC",
            (project_id,),
        ).fetchall()
        chars = [_row_to_char(r) for r in rows]
        for ch in chars:
            vp = conn.execute(
                "SELECT * FROM voice_profiles WHERE character_id = ?",
                (ch["character_id"],),
            ).fetchone()
            ch["voice_profile"] = dict(vp) if vp else None
        return chars


@router.post("/projects/{project_id}/characters")
def create_character(project_id: str, payload: CharacterCreate) -> dict[str, Any]:
    now = utc_now()
    cid = new_id("char")
    with db_session() as conn:
        proj = conn.execute("SELECT animation_style_id, default_language FROM projects WHERE project_id = ?", (project_id,)).fetchone()
        if not proj:
            raise HTTPException(status_code=404, detail="Project not found")
        style_id = proj["animation_style_id"]
        default_lang = proj["default_language"]

        conn.execute(
            """
            INSERT INTO characters (
                character_id, project_id, name, description, age_category, personality,
                hair_style, hair_color, eye_color, skin_tone, outfit_specs, clothing,
                accessories, height_proportions, body_proportions, default_expressions,
                speaking_style, dialogue_preferences, character_settings_json,
                is_approved, is_locked, version, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 1, 1, ?, ?)
            """,
            (
                cid, project_id, payload.name.strip(), payload.description.strip(),
                payload.age_category, payload.personality.strip(),
                payload.hair_style, payload.hair_color, payload.eye_color, payload.skin_tone,
                payload.outfit_specs.strip(), payload.clothing.strip(), payload.accessories.strip(),
                payload.height_proportions, payload.body_proportions, payload.default_expressions,
                payload.speaking_style, payload.dialogue_preferences.strip(),
                json.dumps(payload.character_settings), now, now,
            ),
        )
        # Create default persistent Voice Profile for this character
        vid = new_id("voice")
        conn.execute(
            """
            INSERT INTO voice_profiles (
                voice_id, project_id, character_id, voice_type, backend, pitch, speed,
                emotion, speaking_style, language, pronunciation_json, created_at, updated_at
            ) VALUES (?, ?, ?, 'Microsoft David Desktop', 'sapi5', 1.0, 1.0, 'calm', ?, ?, '{}', ?, ?)
            """,
            (vid, project_id, cid, payload.speaking_style, default_lang, now, now),
        )
        char_dict = _row_to_char(conn.execute("SELECT * FROM characters WHERE character_id = ?", (cid,)).fetchone())

    if payload.auto_generate_references:
        refs = generate_character_reference_assets(char_dict, style_id)
        with db_session() as conn:
            conn.execute(
                """
                UPDATE characters SET face_reference = ?, body_reference = ?,
                    front_view = ?, side_view = ?, back_view = ?, updated_at = ?
                WHERE character_id = ?
                """,
                (
                    refs["face_reference"], refs["body_reference"],
                    refs["front_view"], refs["side_view"], refs["back_view"],
                    utc_now(), cid,
                ),
            )
            char_dict = _row_to_char(conn.execute("SELECT * FROM characters WHERE character_id = ?", (cid,)).fetchone())
            _record_version(conn, char_dict, "Initial Character Bible creation")
    else:
        with db_session() as conn:
            _record_version(conn, char_dict, "Initial Character Bible creation")

    return char_dict


@router.patch("/characters/{character_id}")
def update_character(character_id: str, payload: CharacterUpdate) -> dict[str, Any]:
    raw = payload.model_dump(exclude_unset=True)
    allow_override = bool(raw.pop("allow_locked_override", False))
    change_note = str(raw.pop("change_note", "Intentional character update"))
    if "character_settings" in raw:
        raw["character_settings_json"] = json.dumps(raw.pop("character_settings") or {})

    with db_session() as conn:
        existing_row = conn.execute("SELECT * FROM characters WHERE character_id = ?", (character_id,)).fetchone()
        if not existing_row:
            raise HTTPException(status_code=404, detail="Character not found")
        existing = _row_to_char(existing_row)

        if existing["is_locked"] and existing["is_approved"] and not allow_override:
            touching_appearance = any(k in APPEARANCE_FIELDS for k in raw)
            if touching_appearance:
                raise HTTPException(
                    status_code=409,
                    detail="Character Bible is approved and locked to protect consistency. Unlock or approve a new version to modify appearance.",
                )

        if raw:
            new_ver = existing["version"] + (1 if any(k in APPEARANCE_FIELDS for k in raw) else 0)
            raw["version"] = new_ver
            raw["updated_at"] = utc_now()
            cols = ", ".join(f"{k} = ?" for k in raw)
            conn.execute(f"UPDATE characters SET {cols} WHERE character_id = ?", list(raw.values()) + [character_id])
            updated = _row_to_char(conn.execute("SELECT * FROM characters WHERE character_id = ?", (character_id,)).fetchone())
            if new_ver != existing["version"]:
                _record_version(conn, updated, change_note)
            return updated
        return existing


@router.post("/characters/{character_id}/approve")
def approve_character(character_id: str) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM characters WHERE character_id = ?", (character_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Character not found")
        conn.execute(
            "UPDATE characters SET is_approved = 1, is_locked = 1, updated_at = ? WHERE character_id = ?",
            (utc_now(), character_id),
        )
        updated = _row_to_char(conn.execute("SELECT * FROM characters WHERE character_id = ?", (character_id,)).fetchone())
        _record_version(conn, updated, f"Approved & Locked v{updated['version']}")
        return updated


@router.post("/characters/{character_id}/lock")
def toggle_character_lock(character_id: str, payload: LockPayload) -> dict[str, Any]:
    with db_session() as conn:
        res = conn.execute(
            "UPDATE characters SET is_locked = ?, updated_at = ? WHERE character_id = ?",
            (1 if payload.is_locked else 0, utc_now(), character_id),
        )
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Character not found")
        return _row_to_char(conn.execute("SELECT * FROM characters WHERE character_id = ?", (character_id,)).fetchone())


@router.post("/characters/{character_id}/generate-references")
def regenerate_character_references(character_id: str) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM characters WHERE character_id = ?", (character_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Character not found")
        char_dict = _row_to_char(row)
        proj = conn.execute("SELECT animation_style_id FROM projects WHERE project_id = ?", (char_dict["project_id"],)).fetchone()
        style_id = proj["animation_style_id"] if proj else "style_3d_cartoon"

    refs = generate_character_reference_assets(char_dict, style_id)
    with db_session() as conn:
        conn.execute(
            """
            UPDATE characters SET face_reference = ?, body_reference = ?,
                front_view = ?, side_view = ?, back_view = ?, updated_at = ?
            WHERE character_id = ?
            """,
            (refs["face_reference"], refs["body_reference"], refs["front_view"], refs["side_view"], refs["back_view"], utc_now(), character_id),
        )
        return _row_to_char(conn.execute("SELECT * FROM characters WHERE character_id = ?", (character_id,)).fetchone())


@router.post("/characters/{character_id}/upload-reference")
async def upload_character_reference(
    character_id: str,
    slot: str = Form("front_view"),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    allowed_slots = {"face_reference", "body_reference", "front_view", "side_view", "back_view"}
    if slot not in allowed_slots:
        raise HTTPException(status_code=400, detail=f"Invalid slot. Choose from {sorted(allowed_slots)}")

    with db_session() as conn:
        row = conn.execute("SELECT * FROM characters WHERE character_id = ?", (character_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Character not found")
        char_dict = _row_to_char(row)

    proj_dir = get_project_dir(char_dict["project_id"])
    char_dir = proj_dir / "characters" / character_id
    char_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(file.filename or "ref.png").suffix or ".png"
    dest = char_dir / f"uploaded_{slot}{ext}"
    with dest.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    rel = dest.relative_to(proj_dir).as_posix()
    with db_session() as conn:
        new_ver = char_dict["version"] + 1
        conn.execute(
            f"UPDATE characters SET {slot} = ?, version = ?, updated_at = ? WHERE character_id = ?",
            (rel, new_ver, utc_now(), character_id),
        )
        updated = _row_to_char(conn.execute("SELECT * FROM characters WHERE character_id = ?", (character_id,)).fetchone())
        _record_version(conn, updated, f"Uploaded custom {slot}")
        return updated


@router.get("/characters/{character_id}/versions")
def list_character_versions(character_id: str) -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM character_versions WHERE character_id = ? ORDER BY version_number DESC, created_at DESC",
            (character_id,),
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["snapshot"] = json.loads(d.pop("snapshot_json") or "{}")
            out.append(d)
        return out


@router.delete("/characters/{character_id}")
def delete_character(character_id: str) -> dict[str, str]:
    with db_session() as conn:
        res = conn.execute("DELETE FROM characters WHERE character_id = ?", (character_id,))
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Character not found")
    return {"deleted": character_id}
