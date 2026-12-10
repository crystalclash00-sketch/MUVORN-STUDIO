"""Tests for MUVORN STUDIO GitHub Profile Studio (portrait dots, real/unavailable GitHub stats, SVG checks, ZIP privacy)."""

from __future__ import annotations

import importlib
import io
import os
import zipfile
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw


@pytest.fixture()
def isolated_gh_env(tmp_path: Path):
    os.environ["MUVORN_PROJECTS_DIR"] = str(tmp_path / "projects")
    os.environ["MUVORN_ASSETS_DIR"] = str(tmp_path / "assets")
    os.environ["MUVORN_MODELS_DIR"] = str(tmp_path / "models")
    os.environ["MUVORN_DB_PATH"] = str(tmp_path / "muvorn_gh_test.db")

    import backend.config as cfg
    import backend.database as db
    import engine.github_profile_engine.exporter as exp
    import backend.routes.github_profile as gh_route

    importlib.reload(cfg)
    importlib.reload(db)
    importlib.reload(exp)
    importlib.reload(gh_route)
    db.init_db()

    app = FastAPI()
    app.include_router(gh_route.router)
    yield TestClient(app), tmp_path


def _make_sample_portrait_bytes() -> bytes:
    img = Image.new("RGB", (260, 300), (240, 242, 245))
    d = ImageDraw.Draw(img)
    # Hair + head + shoulders
    d.ellipse([76, 36, 184, 152], fill=(42, 34, 48))
    d.ellipse([86, 52, 174, 150], fill=(224, 182, 154))
    d.ellipse([108, 86, 122, 98], fill=(30, 35, 50))
    d.ellipse([138, 86, 152, 98], fill=(30, 35, 50))
    d.rounded_rectangle([42, 162, 218, 298], radius=56, fill=(58, 72, 128))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def test_portrait_dots_and_svg_validation_with_long_text(isolated_gh_env, monkeypatch):
    client, tmp_path = isolated_gh_env

    # Stub GitHub fetch so tests run deterministically offline while preserving unavailable contributions check
    import engine.github_profile_engine.exporter as exp

    fake_gh = {
        "username": "crystalclash00-sketch",
        "profile_url": "https://github.com/crystalclash00-sketch",
        "api_mode": "public_rest_api",
        "fetched_at": "2026-12-10T16:00:00+00:00",
        "metrics": {
            "public_repos": 5,
            "owned_non_fork_repos": 4,
            "followers": 12,
            "total_stars": 9,
            "total_forks": 2,
            "contributions_last_year": None,  # Must render honestly as Unavailable
        },
        "top_repos": [
            {
                "name": "MUVORN-STUDIO",
                "description": "Local-first AI animation production studio & toolset.",
                "language": "Python",
                "stars": 7,
                "forks": 2,
                "updated_at": "2026-12-10",
            },
            {
                "name": "vector-sketch",
                "description": "Experimenting with SVG & particle rendering.",
                "language": "TypeScript",
                "stars": 2,
                "forks": 0,
                "updated_at": "2026-12-08",
            },
        ],
        "languages_by_bytes": [("Python", 82000), ("TypeScript", 45000), ("CSS", 4000)],
        "stars_by_repo": [{"name": "MUVORN-STUDIO", "value": 7}, {"name": "vector-sketch", "value": 2}],
        "daily_30d": [{"date": "2026-12-09", "count": 3}, {"date": "2026-12-10", "count": 5}],
        "daily_30d_source": "public_events_30d",
        "forks_series_30d": [],
        "forks_series_available": False,
        "notes": ["Full 1-year contribution count requires server-side GITHUB_TOKEN."],
    }
    monkeypatch.setattr(exp, "fetch_github_profile_data", lambda u: fake_gh)

    portrait_bytes = _make_sample_portrait_bytes()
    long_name = "Aarav & Alexandria Longname-Test"
    res = client.post(
        "/api/github-profile/generate",
        data={
            "username": "crystalclash00-sketch",
            "display_name": long_name,
            "role": "Principal Local-First Animation & Systems Engineer",
            "extra_line": "MUVORN STUDIO • Independent Research Lab",
            "tagline": "Building local-first animation tools & expressive SVGs.",
            "phrases_json": '["Local-first AI tools", "CSS @keyframes SVGs", "Zero fabricated stats"]',
            "theme_color": "teal",
            "links_json": '[{"label":"GitHub","url":"https://github.com/crystalclash00-sketch"}]',
            "enable_daily_action": "true",
        },
        files={"photo": ("me.jpg", portrait_bytes, "image/jpeg")},
    )
    assert res.status_code == 200, res.text
    payload = res.json()

    assert payload["portrait_meta"]["portrait_source"] == "local_photo"
    assert payload["portrait_meta"]["intro_dot_count"] >= 3500
    assert payload["validation"]["passed"] is True, payload["validation"]["checks"]

    out_dir = Path(payload["output_dir"])
    stats_svg = (out_dir / "assets" / "stats.svg").read_text(encoding="utf-8")
    assert "Unavailable" in stats_svg  # Never fabricated!

    # Verify ZIP excludes raw portrait photo & includes workflow
    dl = client.get(payload["download_url"])
    assert dl.status_code == 200
    with zipfile.ZipFile(io.BytesIO(dl.content), "r") as zf:
        names = set(zf.namelist())
        assert "README.md" in names
        assert "assets/hero.svg" in names
        assert "assets/about.svg" in names
        assert "assets/stats.svg" in names
        assert "build.py" in names
        assert ".github/workflows/update-stats.yml" in names
        assert not any("source_portrait" in n or "me.jpg" in n for n in names)

    # Verify history & fetch endpoints
    hist = client.get("/api/github-profile/history").json()
    assert len(hist) == 1
    fetched = client.get(f"/api/github-profile/{payload['bundle_id']}").json()
    assert fetched["bundle_id"] == payload["bundle_id"]


def test_github_fetcher_404_403_and_rest_mode(monkeypatch):
    """Verify honest handling of 404, 403 rate limit, and REST API responses without inventing stats."""
    import engine.github_profile_engine.github_fetcher as gf

    class FakeResp:
        def __init__(self, status_code: int, payload: Any = None, headers: dict[str, str] | None = None):
            self.status_code = status_code
            self._payload = payload or {}
            self.headers = headers or {}

        def json(self):
            return self._payload

    monkeypatch.setattr(gf, "_resolve_server_token", lambda: None)

    monkeypatch.setattr(gf.requests, "get", lambda *a, **kw: FakeResp(404))
    with pytest.raises(ValueError, match="not found"):
        gf.fetch_github_profile_data("nonexistent-user-xyz")

    monkeypatch.setattr(gf.requests, "get", lambda *a, **kw: FakeResp(403, headers={"X-RateLimit-Remaining": "0"}))
    with pytest.raises(RuntimeError, match="rate limit"):
        gf.fetch_github_profile_data("crystalclash00-sketch")

    # Valid REST response with 0 stars / no forks -> contributions_last_year must remain None
    def fake_get(url, *args, **kwargs):
        if url.endswith("/users/octo"):
            return FakeResp(200, {"login": "octo", "public_repos": 1, "followers": 3, "html_url": "https://github.com/octo"})
        if url.endswith("/users/octo/repos"):
            return FakeResp(200, [{
                "name": "demo-repo",
                "fork": False,
                "description": "",
                "language": "Python",
                "stargazers_count": 0,
                "forks_count": 0,
                "pushed_at": "2026-12-10T00:00:00Z",
                "languages_url": "https://api.github.com/repos/octo/demo-repo/languages",
            }])
        if url.endswith("/languages"):
            return FakeResp(200, {"Python": 1200})
        if url.endswith("/events/public"):
            return FakeResp(200, [])
        return FakeResp(404)

    monkeypatch.setattr(gf.requests, "get", fake_get)
    data = gf.fetch_github_profile_data("octo")
    assert data["username"] == "octo"
    assert data["metrics"]["contributions_last_year"] is None
    assert data["forks_series_available"] is False
    assert data["top_repos"][0]["description"] == "No description provided in repository."


def test_real_public_github_api_live_optional():
    """Verify real public GitHub REST API integration when rate limit allows."""
    from engine.github_profile_engine.github_fetcher import fetch_github_profile_data

    try:
        data = fetch_github_profile_data("crystalclash00-sketch")
    except RuntimeError as exc:
        if "rate limit" in str(exc).lower():
            pytest.skip(f"Live GitHub REST API rate-limited from this IP: {exc}")
        raise
    assert data["username"].lower() == "crystalclash00-sketch"
    assert data["metrics"]["public_repos"] >= 1
    assert data["metrics"]["contributions_last_year"] is None
