"""Comprehensive End-to-End Acceptance Test Suite for MUVORN STUDIO."""

from __future__ import annotations

import importlib
import json
import os
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.config import FFPROBE_BIN


def _ffprobe_info(video_path: Path) -> dict:
    assert FFPROBE_BIN, "ffprobe must be installed to validate exported MP4s"
    res = subprocess.run(
        [FFPROBE_BIN, "-v", "quiet", "-print_format", "json", "-show_streams", "-show_format", str(video_path)],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert res.returncode == 0, f"ffprobe failed: {res.stderr}"
    return json.loads(res.stdout)


@pytest.fixture(scope="module")
def studio_env(tmp_path_factory: pytest.TempPathFactory):
    base = tmp_path_factory.mktemp("muvorn_test_ws")
    os.environ["MUVORN_PROJECTS_DIR"] = str(base / "projects")
    os.environ["MUVORN_ASSETS_DIR"] = str(base / "assets")
    os.environ["MUVORN_MODELS_DIR"] = str(base / "models")
    os.environ["MUVORN_DB_PATH"] = str(base / "muvorn_test.db")

    import backend.config as cfg
    import backend.database as db
    import backend.main as main_mod

    importlib.reload(cfg)
    importlib.reload(db)
    importlib.reload(main_mod)
    db.init_db()

    client = TestClient(main_mod.app)
    yield client, base, db, main_mod


def test_01_startup_and_hardware_capabilities(studio_env):
    client, _, _, _ = studio_env
    r = client.get("/api/system/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    caps = client.get("/api/system/capabilities").json()
    assert caps["hardware"]["acceleration"]["cuda"] is False
    assert caps["hardware"]["tools"]["ffmpeg"]["installed"] is True
    eng_ids = {e["engine_id"]: e for e in caps["animation_engines"]}
    assert eng_ids["layered_2d_rig"]["status"] == "ready"


def test_02_series_characters_voices_script_scenes_and_exports(studio_env):
    client, base, db, main_mod = studio_env

    # 1. Create Series ("The Mystery Town") -> creates isolated Series Project + Ep 01
    s_res = client.post(
        "/api/series",
        json={
            "title": "The Mystery Town",
            "description": "Two friends uncover secrets beneath their quiet town.",
            "world_settings": "Autumn cobblestone town with hidden subterranean passages.",
            "locations": ["Town Square", "Secret Basement"],
            "default_style_id": "style_3d_cartoon",
            "orientation": "LANDSCAPE",
            "width": 1280,
            "height": 720,
            "fps": 24,
            "default_language": "English",
        },
    )
    assert s_res.status_code == 200
    proj = s_res.json()["project"]
    pid = proj["project_id"]

    # Fetch episodes -> Ep 01 exists
    eps = client.get(f"/api/projects/{pid}/episodes").json()
    assert len(eps) == 1
    ep1_id = eps[0]["episode_id"]

    # Add Episode 02
    ep2 = client.post(
        f"/api/projects/{pid}/episodes",
        json={"title": "The Secret Basement", "synopsis": "Alex and Mia follow the letter clues."},
    ).json()
    ep2_id = ep2["episode_id"]

    # 2. Create Characters (Alex & Mia) with Character Bible & auto-generated references
    alex = client.post(
        f"/api/projects/{pid}/characters",
        json={
            "name": "Alex",
            "description": "Curious young investigator",
            "age_category": "Teen",
            "personality": "Brave and observant",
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
            "description": "Quick-witted archivist",
            "age_category": "Teen",
            "personality": "Analytical and loyal",
            "hair_style": "Long dark ponytail",
            "hair_color": "#1E1B4B",
            "eye_color": "#9D4EDD",
            "skin_tone": "#E8B89A",
            "clothing": "Purple cloak and boots",
            "accessories": "scarf",
        },
    ).json()

    proj_dir = Path(os.environ["MUVORN_PROJECTS_DIR"]) / pid
    for ch in (alex, mia):
        for slot in ("face_reference", "front_view", "side_view", "back_view", "body_reference"):
            assert ch[slot], f"Missing {slot} for {ch['name']}"
            assert (proj_dir / ch[slot]).exists()

    # Approve & Lock Alex & Mia
    alex = client.post(f"/api/characters/{alex['character_id']}/approve").json()
    mia = client.post(f"/api/characters/{mia['character_id']}/approve").json()
    assert alex["is_approved"] == 1 and alex["is_locked"] == 1

    # Consistency lock test: editing locked appearance without override must return 409
    blocked = client.patch(
        f"/api/characters/{alex['character_id']}",
        json={"hair_color": "#FF0000"},
    )
    assert blocked.status_code == 409

    # Intentional override creates v2 in version history
    alex_v2 = client.patch(
        f"/api/characters/{alex['character_id']}",
        json={"accessories": "glasses, satchel", "allow_locked_override": True, "change_note": "Added satchel"},
    ).json()
    assert alex_v2["version"] == 2
    versions = client.get(f"/api/characters/{alex['character_id']}/versions").json()
    assert len(versions) >= 2

    # 3. Assign distinct local Voice Profiles & test audition TTS
    vp_alex = client.put(
        f"/api/characters/{alex['character_id']}/voice",
        json={
            "backend": "sapi5",
            "voice_type": "Microsoft David Desktop",
            "pitch": 0.96,
            "speed": 1.0,
            "emotion": "serious",
            "language": "English",
        },
    ).json()
    vp_mia = client.put(
        f"/api/characters/{mia['character_id']}/voice",
        json={
            "backend": "sapi5",
            "voice_type": "Microsoft Zira Desktop",
            "pitch": 1.08,
            "speed": 1.02,
            "emotion": "mysterious",
            "language": "English",
        },
    ).json()
    assert vp_alex["voice_type"] == "Microsoft David Desktop"
    assert vp_mia["voice_type"] == "Microsoft Zira Desktop"

    aud = client.post(
        "/api/voices/audition",
        json={
            "project_id": pid,
            "character_id": alex["character_id"],
            "text": "What is this?",
            "backend": "sapi5",
            "voice_type": "Microsoft David Desktop",
            "emotion": "mysterious",
        },
    ).json()
    assert aud["duration"] > 0.2
    assert Path(aud["audio_path"]).exists()

    # 4. Script Import, Analysis & Approval (Episode 01)
    script_ep1 = (
        "SCENE 01: Town Square\n"
        "Location: Town Square\n"
        "Alex: What is this?\n"
        "Mia: I think someone left it here.\n"
        "Alex picks up the mysterious letter.\n"
    )
    scr1 = client.post(
        f"/api/projects/{pid}/scripts",
        json={"episode_id": ep1_id, "title": "Ep 01 Script", "content": script_ep1},
    ).json()
    analyzed1 = client.post(f"/api/scripts/{scr1['script_id']}/analyze").json()
    assert analyzed1["analysis"]["scene_count"] == 1
    # Verify exact dialogue preserved
    dlg = analyzed1["analysis"]["scenes"][0]["dialogue"]
    assert dlg[0]["speaker"] == "Alex" and dlg[0]["text"] == "What is this?"
    assert dlg[1]["speaker"] == "Mia" and dlg[1]["text"] == "I think someone left it here."

    app1 = client.post(f"/api/scripts/{scr1['script_id']}/approve-scenes", json={"episode_id": ep1_id}).json()
    assert app1["scene_count"] == 1
    sc1_id = app1["scenes"][0]["scene_id"]

    # Scene Edit, Duplicate, Reorder, Delete
    dup = client.post(f"/api/scenes/{sc1_id}/duplicate").json()
    reordered = client.post(f"/api/projects/{pid}/scenes/reorder", json={"scene_ids": [dup["scene_id"], sc1_id]}).json()
    assert reordered[0]["scene_id"] == dup["scene_id"]
    client.delete(f"/api/scenes/{dup['scene_id']}")
    client.post(f"/api/projects/{pid}/scenes/reorder", json={"scene_ids": [sc1_id]})

    # 5. Generate Scene 01 (TTS + Multi-track Audio + SRT + 2D Rigged Animation MP4)
    gen1 = client.post(f"/api/scenes/{sc1_id}/generate?sync=true").json()
    assert gen1["scene"]["status"] == "ready"
    scene_mp4 = proj_dir / gen1["scene"]["preview_video_path"]
    assert scene_mp4.exists() and scene_mp4.stat().st_size > 10_000

    # Verify Timeline & Subtitle Editing
    tl = client.get(f"/api/projects/{pid}/timeline?episode_id={ep1_id}").json()
    assert len(tl["tracks"]) == 7
    sub_track = next(t for t in tl["tracks"] if t["track_type"] == "subtitles")
    assert len(sub_track["clips"]) >= 2
    sub_track["clips"][0]["text"] = "What is this?!"
    saved_tl = client.put(f"/api/projects/{pid}/timeline", json={"episode_id": ep1_id, "tracks": tl["tracks"]}).json()
    assert next(t for t in saved_tl["tracks"] if t["track_type"] == "subtitles")["clips"][0]["text"] == "What is this?!"

    # 6. Landscape Export (16:9 -> 1280x720)
    exp_land = client.post(
        f"/api/projects/{pid}/export",
        json={"episode_id": ep1_id, "resolution": "720p", "aspect_ratio": "16:9", "fps": 24, "sync": True},
    ).json()
    land_path = Path(exp_land["output_path"])
    assert land_path.exists()
    land_info = _ffprobe_info(land_path)
    v_stream = next(s for s in land_info["streams"] if s["codec_type"] == "video")
    a_stream = next(s for s in land_info["streams"] if s["codec_type"] == "audio")
    assert v_stream["width"] == 1280 and v_stream["height"] == 720
    assert a_stream["codec_name"] == "aac"

    # 7. Episode 02 reuses exact same locked characters & voices!
    script_ep2 = "SCENE 01: Secret Basement\nLocation: Secret Basement\nMia: Look at the markings.\n"
    scr2 = client.post(
        f"/api/projects/{pid}/scripts",
        json={"episode_id": ep2_id, "title": "Ep 02 Script", "content": script_ep2},
    ).json()
    client.post(f"/api/scripts/{scr2['script_id']}/analyze")
    app2 = client.post(f"/api/scripts/{scr2['script_id']}/approve-scenes", json={"episode_id": ep2_id}).json()
    sc2_id = app2["scenes"][0]["scene_id"]
    gen2 = client.post(f"/api/scenes/{sc2_id}/generate?sync=true").json()
    assert gen2["scene"]["status"] == "ready"

    # Verify Episode 02 used the same characters & voices
    chars_after = client.get(f"/api/projects/{pid}/characters").json()
    assert len(chars_after) == 2
    assert {c["name"] for c in chars_after} == {"Alex", "Mia"}
    assert chars_after[0]["voice_profile"]["voice_type"] == "Microsoft David Desktop"

    # 8. Portrait Export (9:16 -> 720x1280)
    exp_port = client.post(
        f"/api/projects/{pid}/export",
        json={"episode_id": ep2_id, "resolution": "720p", "aspect_ratio": "9:16", "fps": 24, "sync": True},
    ).json()
    port_path = Path(exp_port["output_path"])
    assert port_path.exists()
    port_info = _ffprobe_info(port_path)
    pv_stream = next(s for s in port_info["streams"] if s["codec_type"] == "video")
    assert pv_stream["width"] == 720 and pv_stream["height"] == 1280

    # 9. Project Isolation Verification: Separate project has empty isolated Character Library
    iso_proj = client.post(
        "/api/projects",
        json={
            "name": "Orbital Relay",
            "project_type": "Short Animation",
            "animation_style_id": "style_anime",
            "orientation": "PORTRAIT",
            "width": 1080,
            "height": 1920,
            "fps": 24,
        },
    ).json()
    iso_chars = client.get(f"/api/projects/{iso_proj['project_id']}/characters").json()
    assert iso_chars == []

    # 10. Project Backup ZIP + Simulated Application Restart Recovery
    bkp = client.post(f"/api/projects/{pid}/backup").json()
    assert Path(bkp["backup_path"]).exists()

    importlib.reload(db)
    importlib.reload(main_mod)
    db.init_db()
    fresh_client = TestClient(main_mod.app)
    recovered_projs = fresh_client.get("/api/projects").json()
    assert any(p["project_id"] == pid for p in recovered_projs)
    recovered_chars = fresh_client.get(f"/api/projects/{pid}/characters").json()
    assert len(recovered_chars) == 2
