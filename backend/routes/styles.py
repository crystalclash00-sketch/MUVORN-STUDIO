"""Animation Style Engine routes."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.database import db_session, new_id, utc_now

router = APIRouter(prefix="/api/styles", tags=["styles"])


class StyleCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    description: str = ""
    lighting_preferences: str = ""
    color_palette: list[str] = Field(default_factory=lambda: ["#09090B", "#00F0FF", "#9D4EDD", "#F8FAFC"])
    camera_language: str = ""
    rendering_preferences: str = ""
    character_rendering: str = ""
    environment_rendering: str = ""


def _row_to_style(row: Any) -> dict[str, Any]:
    d = dict(row)
    d["reference_images"] = json.loads(d.pop("reference_images_json") or "[]")
    d["color_palette"] = json.loads(d.pop("color_palette_json") or "[]")
    return d


@router.get("")
def list_styles() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM animation_styles ORDER BY is_custom ASC, created_at ASC").fetchall()
        return [_row_to_style(r) for r in rows]


@router.post("")
def create_custom_style(payload: StyleCreate) -> dict[str, Any]:
    sid = new_id("style_custom")
    now = utc_now()
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO animation_styles (
                style_id, name, description, reference_images_json,
                lighting_preferences, color_palette_json, camera_language,
                rendering_preferences, character_rendering, environment_rendering,
                is_custom, created_at
            ) VALUES (?, ?, ?, '[]', ?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (
                sid,
                payload.name.strip(),
                payload.description.strip(),
                payload.lighting_preferences.strip(),
                json.dumps(payload.color_palette),
                payload.camera_language.strip(),
                payload.rendering_preferences.strip(),
                payload.character_rendering.strip(),
                payload.environment_rendering.strip(),
                now,
            ),
        )
        row = conn.execute("SELECT * FROM animation_styles WHERE style_id = ?", (sid,)).fetchone()
        return _row_to_style(row)


@router.delete("/{style_id}")
def delete_custom_style(style_id: str) -> dict[str, str]:
    with db_session() as conn:
        row = conn.execute("SELECT is_custom FROM animation_styles WHERE style_id = ?", (style_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Style not found")
        if not row["is_custom"]:
            raise HTTPException(status_code=400, detail="Built-in preset styles cannot be deleted")
        conn.execute("DELETE FROM animation_styles WHERE style_id = ?", (style_id,))
    return {"deleted": style_id}
