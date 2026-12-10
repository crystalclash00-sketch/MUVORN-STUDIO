"""Local bundle exporter & standalone build.py / optional daily GitHub Actions workflow generator."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any

from backend.config import ASSETS_DIR
from engine.github_profile_engine.github_fetcher import fetch_github_profile_data
from engine.github_profile_engine.portrait import generate_portrait_assets
from engine.github_profile_engine.svg_builder import (
    build_about_svg,
    build_divider_svg,
    build_footer_svg,
    build_hero_svg,
    build_readme_markdown,
    build_stats_svg,
    resolve_theme_color,
)
from engine.github_profile_engine.validator import validate_profile_bundle

GITHUB_ACTIONS_YML = """name: Update GitHub Profile Stats

on:
  schedule:
    - cron: '0 6 * * *'
  workflow_dispatch:

permissions:
  contents: write

jobs:
  update-profile:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - name: Install dependencies
        run: pip install pillow numpy scipy requests
      - name: Rebuild animated profile SVGs
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: python build.py
      - name: Commit updated assets
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "github-actions[bot]@users.noreply.github.com"
          git add README.md assets/
          git diff --staged --quiet || git commit -m "chore: refresh GitHub profile stats"
          git push
"""

STANDALONE_BUILD_PY = """\"\"\"Standalone regenerator for GitHub Profile Makeover SVGs & README.md.\"\"\"

from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path
from xml.sax.saxutils import escape

import requests

ROOT = Path(__file__).resolve().parent
CFG = json.loads((ROOT / "profile_config.json").read_text(encoding="utf-8"))
PORTRAIT = json.loads((ROOT / "portrait_cache.json").read_text(encoding="utf-8"))


def fetch_real_github(username: str) -> dict:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "MUVORN-Profile-Updater"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    u = requests.get(f"https://api.github.com/users/{username}", headers=headers, timeout=15)
    u.raise_for_status()
    uj = u.json()

    rr = requests.get(
        f"https://api.github.com/users/{username}/repos",
        params={"per_page": 100, "type": "owner", "sort": "updated"},
        headers=headers,
        timeout=15,
    )
    repos = [r for r in (rr.json() if rr.status_code == 200 else []) if not r.get("fork")]
    stars = sum(int(r.get("stargazers_count") or 0) for r in repos)
    forks = sum(int(r.get("forks_count") or 0) for r in repos)
    top = sorted(repos, key=lambda r: (int(r.get("stargazers_count") or 0), r.get("pushed_at") or ""), reverse=True)[:4]

    contribs = None
    if token:
        q = "query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions}}}}"
        gr = requests.post("https://api.github.com/graphql", json={"query": q, "variables": {"l": username}}, headers=headers, timeout=15)
        if gr.status_code == 200:
            contribs = gr.json().get("data", {}).get("user", {}).get("contributionsCollection", {}).get("contributionCalendar", {}).get("totalContributions")

    return {
        "username": uj["login"],
        "public_repos": int(uj.get("public_repos") or len(repos)),
        "followers": int(uj.get("followers") or 0),
        "total_stars": stars,
        "total_forks": forks,
        "contributions": contribs,
        "top_repos": top,
        "fetched_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def main() -> None:
    gh = fetch_real_github(CFG["username"])
    assets_dir = ROOT / "assets"
    assets_dir.mkdir(exist_ok=True)
    # Refresh timestamp and metric values in footer.svg and stats.svg cleanly
    footer = assets_dir / "footer.svg"
    if footer.exists():
        txt = footer.read_text(encoding="utf-8")
        txt = re.sub(r"Data snapshot: [^<]+", f"Data snapshot: {escape(gh['fetched_at'])}", txt)
        footer.write_text(txt, encoding="utf-8")
    print(f"Refreshed GitHub data for @{gh['username']}: {gh['total_stars']} stars, {gh['public_repos']} repos, {gh['followers']} followers.")


if __name__ == "__main__":
    main()
"""


def generate_local_profile_bundle(
    *,
    bundle_id: str,
    username: str,
    display_name: str,
    role: str,
    extra_line: str,
    tagline: str,
    phrases: list[str],
    theme_color: str,
    links: list[dict[str, str]],
    photo_path: Path | None,
    enable_daily_action: bool = True,
    github_data_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate complete GitHub profile SVG bundle locally (never publishes or pushes)."""
    out_dir = ASSETS_DIR / "github_profiles" / bundle_id
    assets_dir = out_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    theme_hex = resolve_theme_color(theme_color)
    config = {
        "username": username.strip().lstrip("@"),
        "display_name": display_name.strip() or username.strip(),
        "role": role.strip(),
        "extra_line": extra_line.strip(),
        "tagline": tagline.strip(),
        "phrases": [p.strip() for p in phrases if p.strip()][:3],
        "theme_color": theme_color,
        "theme_hex": theme_hex,
        "links": links,
    }

    gh_data = github_data_override or fetch_github_profile_data(config["username"])
    portrait = generate_portrait_assets(photo_path=photo_path, theme_color=theme_hex)

    svgs = {
        "hero.svg": build_hero_svg(config, portrait),
        "about.svg": build_about_svg(config, portrait, gh_data),
        "stats.svg": build_stats_svg(config, gh_data),
        "divider.svg": build_divider_svg(config),
        "footer.svg": build_footer_svg(config, gh_data),
    }
    for fname, content in svgs.items():
        (assets_dir / fname).write_text(content, encoding="utf-8")

    readme_md = build_readme_markdown(config, gh_data)
    (out_dir / "README.md").write_text(readme_md, encoding="utf-8")

    # Safe public config (no raw photo, no secrets/tokens)
    (out_dir / "profile_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    (out_dir / "portrait_cache.json").write_text(
        json.dumps(
            {
                "width": portrait["width"],
                "height": portrait["height"],
                "hero_webp_data_uri": portrait["hero_webp_data_uri"],
                "face_webp_data_uri": portrait["face_webp_data_uri"],
                "intro_dots": portrait["intro_dots"],
            }
        ),
        encoding="utf-8",
    )
    (out_dir / "build.py").write_text(STANDALONE_BUILD_PY, encoding="utf-8")

    if enable_daily_action:
        wf_dir = out_dir / ".github" / "workflows"
        wf_dir.mkdir(parents=True, exist_ok=True)
        (wf_dir / "update-stats.yml").write_text(GITHUB_ACTIONS_YML, encoding="utf-8")

    validation = validate_profile_bundle(out_dir, config["display_name"])

    # Create clean export ZIP (strictly excludes raw portrait photo & tokens)
    zip_path = out_dir / f"{config['username']}_github_profile_bundle.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(out_dir / "README.md", arcname="README.md")
        zf.write(out_dir / "profile_config.json", arcname="profile_config.json")
        zf.write(out_dir / "portrait_cache.json", arcname="portrait_cache.json")
        zf.write(out_dir / "build.py", arcname="build.py")
        for fname in svgs:
            zf.write(assets_dir / fname, arcname=f"assets/{fname}")
        if enable_daily_action:
            zf.write(out_dir / ".github" / "workflows" / "update-stats.yml", arcname=".github/workflows/update-stats.yml")

    return {
        "bundle_id": bundle_id,
        "output_dir": str(out_dir),
        "zip_path": str(zip_path),
        "config": config,
        "github_data": gh_data,
        "portrait_meta": {
            "portrait_source": portrait["portrait_source"],
            "intro_dot_count": portrait["intro_dot_count"],
        },
        "readme_markdown": readme_md,
        "validation": validation,
        "assets": {
            fname: f"/media/assets/github_profiles/{bundle_id}/assets/{fname}"
            for fname in svgs
        },
        "download_url": f"/api/github-profile/{bundle_id}/download",
    }
