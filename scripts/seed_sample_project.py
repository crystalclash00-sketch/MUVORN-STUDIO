"""Seed a complete sample Series ('The Mystery Town') and an isolated second Project."""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from backend.database import init_db
from backend.main import app


def seed() -> None:
    init_db()
    client = TestClient(app)

    existing = client.get("/api/projects").json()
    if any(p["name"] == "The Mystery Town" for p in existing):
        print("Sample project 'The Mystery Town' already exists.")
        return

    print("Creating sample Series: The Mystery Town...")
    s_res = client.post(
        "/api/series",
        json={
            "title": "The Mystery Town",
            "description": "Sample multi-episode animated mystery series.",
            "world_settings": "Foggy cobblestone town hiding an underground archive.",
            "locations": ["Town Square", "Secret Basement"],
            "default_style_id": "style_3d_cartoon",
            "orientation": "LANDSCAPE",
            "width": 1280,
            "height": 720,
            "fps": 24,
            "default_language": "English",
        },
    ).json()
    pid = s_res["project"]["project_id"]
    eps = client.get(f"/api/projects/{pid}/episodes").json()
    ep1_id = eps[0]["episode_id"]

    ep2 = client.post(
        f"/api/projects/{pid}/episodes",
        json={"title": "The Missing Key", "synopsis": "Following the wax seal into the basement."},
    ).json()

    alex = client.post(
        f"/api/projects/{pid}/characters",
        json={
            "name": "Alex",
            "description": "Resourceful young explorer",
            "age_category": "Teen",
            "personality": "Curious and brave",
            "hair_style": "Short tousled",
            "hair_color": "#2A1F1D",
            "eye_color": "#00F0FF",
            "skin_tone": "#F1C7A8",
            "clothing": "Navy jacket with cyan trim",
            "accessories": "glasses",
        },
    ).json()
    mia = client.post(
        f"/api/projects/{pid}/characters",
        json={
            "name": "Mia",
            "description": "Clever mystery solver",
            "age_category": "Teen",
            "personality": "Observant and calm",
            "hair_style": "Long dark ponytail",
            "hair_color": "#1E1B4B",
            "eye_color": "#9D4EDD",
            "skin_tone": "#E8B89A",
            "clothing": "Purple cloak and dark boots",
            "accessories": "scarf",
        },
    ).json()

    client.post(f"/api/characters/{alex['character_id']}/approve")
    client.post(f"/api/characters/{mia['character_id']}/approve")

    client.put(
        f"/api/characters/{alex['character_id']}/voice",
        json={"backend": "sapi5", "voice_type": "Microsoft David Desktop", "pitch": 0.96, "speed": 1.0, "emotion": "serious"},
    )
    client.put(
        f"/api/characters/{mia['character_id']}/voice",
        json={"backend": "sapi5", "voice_type": "Microsoft Zira Desktop", "pitch": 1.08, "speed": 1.02, "emotion": "mysterious"},
    )

    ep1_script = (ROOT / "templates" / "mystery_town_ep01.md").read_text(encoding="utf-8")
    scr1 = client.post(f"/api/projects/{pid}/scripts", json={"episode_id": ep1_id, "title": "The Strange Visitor", "content": ep1_script}).json()
    client.post(f"/api/scripts/{scr1['script_id']}/analyze")
    app1 = client.post(f"/api/scripts/{scr1['script_id']}/approve-scenes", json={"episode_id": ep1_id}).json()
    for sc in app1["scenes"]:
        client.post(f"/api/scenes/{sc['scene_id']}/generate?sync=true")

    ep2_script = (ROOT / "templates" / "mystery_town_ep02.md").read_text(encoding="utf-8")
    scr2 = client.post(f"/api/projects/{pid}/scripts", json={"episode_id": ep2["episode_id"], "title": "The Missing Key", "content": ep2_script}).json()
    client.post(f"/api/scripts/{scr2['script_id']}/analyze")
    client.post(f"/api/scripts/{scr2['script_id']}/approve-scenes", json={"episode_id": ep2["episode_id"]})

    # Export Episode 01 sample MP4
    client.post(f"/api/projects/{pid}/export", json={"episode_id": ep1_id, "resolution": "720p", "aspect_ratio": "16:9", "fps": 24, "sync": True})

    # Create independent second project to demonstrate isolated Character Libraries
    client.post(
        "/api/projects",
        json={
            "name": "Orbital Relay (Independent Portrait Demo)",
            "description": "Separate isolated project with Portrait 9:16 framing.",
            "project_type": "Short Animation",
            "animation_style_id": "style_anime",
            "orientation": "PORTRAIT",
            "width": 1080,
            "height": 1920,
            "fps": 24,
        },
    )
    print("Sample projects seeded successfully.")


if __name__ == "__main__":
    seed()
