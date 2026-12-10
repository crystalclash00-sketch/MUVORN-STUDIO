"""Real GitHub API fetcher (public REST API + optional server-side GITHUB_TOKEN GraphQL). Never fabricates data."""

from __future__ import annotations

import base64
import datetime as dt
import os
import re
import shutil
import subprocess
from typing import Any

import requests


def _resolve_server_token() -> str | None:
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        return tok.strip()
    if shutil.which("gh"):
        try:
            res = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=4)
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip()
        except Exception:
            pass
    return None


def _github_headers(token: str | None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "MUVORN-STUDIO-GitHubProfileStudio/1.0",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _extract_readme_summary(owner: str, repo: str, headers: dict[str, str]) -> str:
    """Fetch repo README via GitHub API and extract a clean one-line summary if description is empty."""
    try:
        r = requests.get(f"https://api.github.com/repos/{owner}/{repo}/readme", headers=headers, timeout=6)
        if r.status_code != 200:
            return ""
        data = r.json()
        content = data.get("content", "")
        if not content:
            return ""
        text = base64.b64decode(content).decode("utf-8", errors="ignore")
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or line.startswith("!") or line.startswith("<") or line.startswith("[!"):
                continue
            line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
            line = re.sub(r"[`*_>]", "", line).strip()
            if len(line) >= 12:
                return (line[:86] + "...") if len(line) > 89 else line
    except Exception:
        pass
    return ""


def _fetch_graphql_contributions(username: str, token: str) -> dict[str, Any] | None:
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    try:
        r = requests.post(
            "https://api.github.com/graphql",
            json={"query": query, "variables": {"login": username}},
            headers={"Authorization": f"Bearer {token}", "User-Agent": "MUVORN-STUDIO"},
            timeout=10,
        )
        if r.status_code != 200:
            return None
        payload = r.json()
        cal = payload.get("data", {}).get("user", {}).get("contributionsCollection", {}).get("contributionCalendar")
        if not cal:
            return None
        days = []
        for wk in cal.get("weeks", []):
            for d in wk.get("contributionDays", []):
                days.append({"date": d["date"], "count": int(d["contributionCount"])})
        return {
            "total_contributions": int(cal["totalContributions"]),
            "last_30_days": days[-30:],
        }
    except Exception:
        return None


def fetch_github_profile_data(username: str) -> dict[str, Any]:
    """Fetch real GitHub profile, repos, languages, and activity without inventing missing data."""
    clean_user = (username or "").strip().lstrip("@")
    if not clean_user:
        raise ValueError("GitHub username is required.")

    token = _resolve_server_token()
    headers = _github_headers(token)
    mode = "graphql_plus_rest" if token else "public_rest_api"
    notes: list[str] = []

    user_resp = requests.get(f"https://api.github.com/users/{clean_user}", headers=headers, timeout=10)
    if user_resp.status_code == 404:
        raise ValueError(f"GitHub user '{clean_user}' was not found.")
    if user_resp.status_code == 403:
        rem = user_resp.headers.get("X-RateLimit-Remaining", "0")
        raise RuntimeError(
            f"GitHub REST API rate limit exceeded (remaining={rem}). Try again later or set server-side GITHUB_TOKEN / gh auth login."
        )
    if user_resp.status_code != 200:
        raise RuntimeError(f"GitHub API returned HTTP {user_resp.status_code} for user '{clean_user}'.")

    user_json = user_resp.json()

    repos_resp = requests.get(
        f"https://api.github.com/users/{clean_user}/repos",
        params={"per_page": 100, "type": "owner", "sort": "updated"},
        headers=headers,
        timeout=10,
    )
    all_repos = repos_resp.json() if repos_resp.status_code == 200 else []
    if repos_resp.status_code != 200:
        notes.append(f"Repositories request returned HTTP {repos_resp.status_code}; repo stats may be incomplete.")

    own_non_fork = [r for r in all_repos if not r.get("fork")]
    total_stars = sum(int(r.get("stargazers_count") or 0) for r in own_non_fork)
    total_forks = sum(int(r.get("forks_count") or 0) for r in own_non_fork)

    # Sort by stars descending, then pushed_at descending
    sorted_repos = sorted(
        own_non_fork,
        key=lambda r: (int(r.get("stargazers_count") or 0), r.get("pushed_at") or ""),
        reverse=True,
    )

    top_repos: list[dict[str, Any]] = []
    for repo in sorted_repos[:4]:
        desc = (repo.get("description") or "").strip()
        if not desc:
            desc = _extract_readme_summary(clean_user, repo["name"], headers)
        if not desc:
            desc = "No description provided in repository."
        pushed = (repo.get("pushed_at") or "")[:10]
        top_repos.append({
            "name": repo["name"],
            "description": desc,
            "language": repo.get("language") or "Plain",
            "stars": int(repo.get("stargazers_count") or 0),
            "forks": int(repo.get("forks_count") or 0),
            "updated_at": pushed or "N/A",
        })

    # Real language bytes from top up to 8 non-fork repos
    lang_bytes: dict[str, int] = {}
    for repo in sorted_repos[:8]:
        try:
            lr = requests.get(repo["languages_url"], headers=headers, timeout=6)
            if lr.status_code == 200:
                for lang, bcount in lr.json().items():
                    lang_bytes[lang] = lang_bytes.get(lang, 0) + int(bcount)
        except Exception:
            continue

    # Stars by repo for donut chart (only repos with >0 stars)
    stars_by_repo = [
        {"name": r["name"], "value": int(r.get("stargazers_count") or 0)}
        for r in sorted_repos
        if int(r.get("stargazers_count") or 0) > 0
    ][:5]

    # Contributions & 30-day activity
    contributions_last_year: int | None = None
    daily_30d: list[dict[str, Any]] = []
    daily_30d_source = "unavailable"

    if token:
        gql = _fetch_graphql_contributions(clean_user, token)
        if gql:
            contributions_last_year = gql["total_contributions"]
            daily_30d = gql["last_30_days"]
            daily_30d_source = "graphql_contributions"

    if not daily_30d:
        # Derive real public activity events from last 30 days via public REST API
        try:
            ev_resp = requests.get(
                f"https://api.github.com/users/{clean_user}/events/public",
                params={"per_page": 100},
                headers=headers,
                timeout=8,
            )
            if ev_resp.status_code == 200:
                events = ev_resp.json()
                today = dt.date.today()
                day_counts = {(today - dt.timedelta(days=i)).isoformat(): 0 for i in range(29, -1, -1)}
                for ev in events:
                    ev_date = (ev.get("created_at") or "")[:10]
                    if ev_date in day_counts:
                        day_counts[ev_date] += 1
                daily_30d = [{"date": d, "count": c} for d, c in day_counts.items()]
                daily_30d_source = "public_events_30d"
                notes.append(
                    "Full 1-year contribution count requires server-side GITHUB_TOKEN (GraphQL). "
                    "30-day activity chart reflects real public GitHub REST events."
                )
        except Exception:
            notes.append("Could not fetch 30-day public events.")

    # Cumulative forks series across last 30 days (honestly reported from repo metadata/current total)
    # Note: GitHub REST API does not expose historical fork timestamps across 30 days without scanning every repo's /forks;
    # we check actual /forks timestamps on up to top 4 forked repos if any forks exist, else keep honest availability status.
    forks_series_30d: list[dict[str, Any]] = []
    forks_series_available = False
    if total_forks > 0:
        today = dt.date.today()
        start_day = today - dt.timedelta(days=29)
        fork_dates: list[str] = []
        for repo in [r for r in sorted_repos if int(r.get("forks_count") or 0) > 0][:4]:
            try:
                fr = requests.get(
                    f"https://api.github.com/repos/{clean_user}/{repo['name']}/forks",
                    params={"per_page": 50},
                    headers=headers,
                    timeout=6,
                )
                if fr.status_code == 200:
                    for fk in fr.json():
                        fork_dates.append((fk.get("created_at") or "")[:10])
                    forks_series_available = True
            except Exception:
                pass
        if forks_series_available:
            prior = sum(1 for d in fork_dates if d and d < start_day.isoformat())
            running = prior
            for i in range(29, -1, -1):
                day_str = (today - dt.timedelta(days=i)).isoformat()
                running += sum(1 for d in fork_dates if d == day_str)
                forks_series_30d.append({"date": day_str, "count": running})

    return {
        "username": user_json["login"],
        "profile_url": user_json.get("html_url", f"https://github.com/{user_json['login']}"),
        "api_mode": mode,
        "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "metrics": {
            "public_repos": int(user_json.get("public_repos") or len(own_non_fork)),
            "owned_non_fork_repos": len(own_non_fork),
            "followers": int(user_json.get("followers") or 0),
            "total_stars": total_stars,
            "total_forks": total_forks,
            "contributions_last_year": contributions_last_year,  # None if unavailable via public REST
        },
        "top_repos": top_repos,
        "languages_by_bytes": sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:5],
        "stars_by_repo": stars_by_repo,
        "daily_30d": daily_30d,
        "daily_30d_source": daily_30d_source,
        "forks_series_30d": forks_series_30d,
        "forks_series_available": forks_series_available,
        "notes": notes,
    }
