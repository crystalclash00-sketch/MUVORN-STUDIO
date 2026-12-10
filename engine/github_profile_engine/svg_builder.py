"""Generates GitHub-compatible 1000px animated SVGs (CSS @keyframes only, no JS/SMIL/external URLs) and README.md."""

from __future__ import annotations

import math
import random
import textwrap
from typing import Any
from urllib.parse import quote
from xml.sax.saxutils import escape

from engine.github_profile_engine.portrait import hex_to_rgb, rgb_to_hex

THEME_PRESETS: dict[str, str] = {
    "lavender": "#A78BFA",
    "teal": "#2DD4BF",
    "cyan": "#38BDF8",
    "emerald": "#34D399",
    "rose": "#FB7185",
    "amber": "#FBBF24",
    "indigo": "#818CF8",
}

# 3 color-blind-safe chart colors (Okabe-Ito inspired)
CB_SAFE_COLORS = ("#56B4E9", "#E69F00", "#CC79A7")


def resolve_theme_color(theme_input: str) -> str:
    val = (theme_input or "lavender").strip()
    if val.lower() in THEME_PRESETS:
        return THEME_PRESETS[val.lower()]
    if val.startswith("#") and len(val) in (4, 7):
        return val
    return THEME_PRESETS["lavender"]


def _mix(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(c1[0] * (1 - t) + c2[0] * t),
        int(c1[1] * (1 - t) + c2[1] * t),
        int(c1[2] * (1 - t) + c2[2] * t),
    )


def _theme_palette(theme_hex: str) -> dict[str, str]:
    acc = hex_to_rgb(theme_hex, (167, 139, 250))
    bg_deep = _mix((11, 10, 18), acc, 0.08)
    bg_mid = _mix((20, 18, 34), acc, 0.14)
    card_bg = _mix((22, 20, 38), acc, 0.11)
    soft = _mix(acc, (255, 255, 255), 0.35)
    bright = _mix(acc, (255, 255, 255), 0.65)
    return {
        "accent": rgb_to_hex(acc),
        "soft": rgb_to_hex(soft),
        "bright": rgb_to_hex(bright),
        "bg_deep": rgb_to_hex(bg_deep),
        "bg_mid": rgb_to_hex(bg_mid),
        "card_bg": rgb_to_hex(card_bg),
    }


def _fit_font_size(text: str, max_px: float, base_size: float, min_size: float, char_factor: float = 0.58) -> float:
    if not text:
        return base_size
    est = len(text) * base_size * char_factor
    if est <= max_px:
        return base_size
    scaled = max_px / max(1.0, len(text) * char_factor)
    return round(max(min_size, min(base_size, scaled)), 1)


def _wrap_fit(text: str, max_chars: int, max_lines: int = 2) -> list[str]:
    cleaned = " ".join((text or "").split())
    if not cleaned:
        return []
    lines = textwrap.wrap(cleaned, width=max_chars)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        if len(lines[-1]) > 3:
            lines[-1] = lines[-1][: max(1, max_chars - 3)].rstrip() + "..."
    return lines


def _ambient_backdrop_defs_and_layers(pal: dict[str, str], height: int, seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    defs = f"""
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{pal['bg_deep']}"/>
      <stop offset="55%" stop-color="{pal['bg_mid']}"/>
      <stop offset="100%" stop-color="{pal['bg_deep']}"/>
    </linearGradient>
    <radialGradient id="auroraA" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{pal['accent']}" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="{pal['accent']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="auroraB" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{pal['soft']}" stop-opacity="0.20"/>
      <stop offset="100%" stop-color="{pal['soft']}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="dotGrid" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{pal['bright']}" fill-opacity="0.09"/>
    </pattern>
    <filter id="softGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="2.4" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    """

    bokeh = []
    for i in range(10):
        bx = rng.randint(40, 960)
        by = rng.randint(30, height - 30)
        br = rng.randint(16, 42)
        bokeh.append(
            f'<circle cx="{bx}" cy="{by}" r="{br}" fill="{pal["soft"]}" fill-opacity="0.04" class="bokeh b{i % 3}"/>'
        )
    stars = []
    for i in range(28):
        sx = rng.randint(24, 976)
        sy = rng.randint(20, height - 20)
        sr = round(rng.uniform(0.9, 2.0), 1)
        stars.append(
            f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{pal["bright"]}" class="star s{i % 4}"/>'
        )

    layers = f"""
    <rect width="1000" height="{height}" rx="22" fill="url(#bgGrad)"/>
    <rect width="1000" height="{height}" rx="22" fill="url(#dotGrid)"/>
    <ellipse cx="220" cy="{int(height * 0.3)}" rx="320" ry="220" fill="url(#auroraA)" class="aurora1"/>
    <ellipse cx="780" cy="{int(height * 0.68)}" rx="340" ry="240" fill="url(#auroraB)" class="aurora2"/>
    {"".join(bokeh)}
    {"".join(stars)}
    <rect x="1" y="1" width="998" height="{height - 2}" rx="21" fill="none" stroke="{pal['accent']}" stroke-opacity="0.28" stroke-width="1.5"/>
    """
    return defs, layers


def _shared_ambient_css() -> str:
    return """
    @keyframes driftA { 0%,100% { transform: translate(0px,0px); } 50% { transform: translate(24px,-16px); } }
    @keyframes driftB { 0%,100% { transform: translate(0px,0px); } 50% { transform: translate(-22px,14px); } }
    @keyframes twinkle { 0%,100% { opacity: 0.15; } 50% { opacity: 0.85; } }
    @keyframes floatBokeh { 0%,100% { transform: translateY(0px); } 50% { transform: translateY(-10px); } }
    .aurora1 { animation: driftA 11s ease-in-out infinite; }
    .aurora2 { animation: driftB 13s ease-in-out infinite; }
    .star { animation: twinkle 4.2s ease-in-out infinite; }
    .s1 { animation-delay: 0.8s; } .s2 { animation-delay: 1.7s; } .s3 { animation-delay: 2.6s; }
    .bokeh { animation: floatBokeh 9s ease-in-out infinite; }
    .b1 { animation-delay: 1.5s; } .b2 { animation-delay: 3.1s; }
    """


def build_hero_svg(config: dict[str, Any], portrait: dict[str, Any]) -> str:
    pal = _theme_palette(config["theme_hex"])
    defs, bg_layers = _ambient_backdrop_defs_and_layers(pal, 480, seed=101)
    rng = random.Random(77)

    display_name = (config.get("display_name") or config["username"]).strip()
    role = (config.get("role") or "").strip()
    extra_line = (config.get("extra_line") or "").strip()
    tagline = (config.get("tagline") or "").strip()
    phrases = [p.strip() for p in (config.get("phrases") or []) if p.strip()][:3]
    if not phrases:
        phrases = ["Building local-first tools", "Crafting clean code", "Shipping open projects"]

    # Portrait placement on RIGHT
    px, py = 618, 44
    pw, ph = portrait["width"], portrait["height"]

    # Scattered particle dots flying into portrait (~3s)
    dot_nodes: list[str] = []
    for idx, d in enumerate(portrait["intro_dots"]):
        cx = round(px + d["x"], 1)
        cy = round(py + d["y"], 1)
        dx = rng.randint(-540, 260)
        dy = rng.randint(-260, 260)
        delay = round((idx % 45) * 0.022, 3)
        dot_nodes.append(
            f'<circle class="pd" cx="{cx}" cy="{cy}" r="{d["r"]}" fill="{d["c"]}" '
            f'style="--dx:{dx}px;--dy:{dy}px;--d:{delay}s"/>'
        )

    # Letter-by-letter typing for name (one <tspan> per character)
    name_size = _fit_font_size(display_name, max_px=510.0, base_size=46.0, min_size=24.0, char_factor=0.6)
    name_tspans = []
    char_step = min(0.06, 1.35 / max(1, len(display_name)))
    for i, ch in enumerate(display_name):
        d_sec = round(0.45 + i * char_step, 3)
        name_tspans.append(
            f'<tspan class="ch" style="animation-delay:{d_sec}s">{escape(ch)}</tspan>'
        )

    role_size = _fit_font_size(role, max_px=515.0, base_size=21.0, min_size=13.5, char_factor=0.53)
    extra_size = _fit_font_size(extra_line, max_px=515.0, base_size=15.0, min_size=11.5, char_factor=0.52)
    tag_lines = _wrap_fit(tagline, max_chars=54, max_lines=2)

    phrase_blocks = []
    for idx, ph_txt in enumerate(phrases):
        p_size = _fit_font_size(f"> {ph_txt}", max_px=495.0, base_size=16.0, min_size=12.0, char_factor=0.55)
        phrase_blocks.append(
            f'<text x="56" y="388" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" '
            f'font-size="{p_size}" fill="{pal["bright"]}" class="phr phr{idx}">&gt; {escape(ph_txt)}</text>'
        )

    tag_svg = "".join(
        f'<text x="48" y="{282 + i * 22}" font-family="system-ui,-apple-system,Segoe UI,sans-serif" '
        f'font-size="14.5" fill="#D4D4D8" class="fadeTag">{escape(ln)}</text>'
        for i, ln in enumerate(tag_lines)
    )

    css = _shared_ambient_css() + f"""
    @keyframes dotFly {{
      0% {{ opacity: 0; transform: translate(var(--dx), var(--dy)) scale(0.35); }}
      20% {{ opacity: 0.95; }}
      85% {{ opacity: 0.92; transform: translate(0px, 0px) scale(1); }}
      100% {{ opacity: 0; transform: translate(0px, 0px) scale(1); }}
    }}
    @keyframes portraitReveal {{
      0%, 72% {{ opacity: 0; transform: scale(0.985); }}
      100% {{ opacity: 1; transform: scale(1); }}
    }}
    @keyframes sweepGlow {{
      0%, 76% {{ opacity: 0; transform: translateX(-80px); }}
      88% {{ opacity: 0.35; }}
      100% {{ opacity: 0; transform: translateX(180px); }}
    }}
    @keyframes charIn {{
      from {{ fill-opacity: 0; }}
      to {{ fill-opacity: 1; }}
    }}
    @keyframes fadeUp {{
      from {{ opacity: 0; transform: translateY(8px); }}
      to {{ opacity: 1; transform: translateY(0px); }}
    }}
    @keyframes phraseLoop {{
      0%, 4% {{ opacity: 0; }}
      8%, 29% {{ opacity: 1; }}
      33%, 100% {{ opacity: 0; }}
    }}
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    .pd {{ animation: dotFly 3.1s cubic-bezier(0.22,1,0.36,1) var(--d) forwards; opacity: 0; }}
    .portraitImg {{ animation: portraitReveal 3.6s ease-out forwards; }}
    .sweep {{ animation: sweepGlow 4.2s ease-out forwards; }}
    .ch {{ fill-opacity: 0; animation: charIn 0.08s linear forwards; }}
    .fadeHi {{ opacity: 0; animation: fadeUp 0.6s ease-out 0.1s forwards; }}
    .fadeRole {{ opacity: 0; animation: fadeUp 0.6s ease-out 1.4s forwards; }}
    .fadeExtra {{ opacity: 0; animation: fadeUp 0.6s ease-out 1.75s forwards; }}
    .fadeTag {{ opacity: 0; animation: fadeUp 0.6s ease-out 2.05s forwards; }}
    .phr {{ opacity: 0; animation: phraseLoop 9s ease-in-out infinite; }}
    .phr0 {{ animation-delay: 2.3s; }}
    .phr1 {{ animation-delay: 5.3s; }}
    .phr2 {{ animation-delay: 8.3s; }}
    .cursor {{ animation: blink 1s step-end infinite; }}
    """

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="480" viewBox="0 0 1000 480" role="img" aria-label="Animated hero banner for {escape(display_name)}">
  <title>{escape(display_name)} — Animated GitHub Profile Hero</title>
  <defs>
    {defs}
    <clipPath id="leftTextClip"><rect x="40" y="30" width="548" height="420"/></clipPath>
    <clipPath id="portraitClip"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="18"/></clipPath>
    <linearGradient id="sweepGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{pal['bright']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{pal['bright']}" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="{pal['bright']}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <style>{css}</style>
  {bg_layers}

  <!-- Left Typography Column -->
  <g clip-path="url(#leftTextClip)">
    <text x="48" y="88" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="14" letter-spacing="3.5" fill="{pal['accent']}" class="fadeHi">HI, I&apos;M</text>
    <text x="48" y="148" font-family="system-ui,-apple-system,Segoe UI,sans-serif" font-weight="800" font-size="{name_size}" fill="#FFFFFF" filter="url(#softGlow)">{"".join(name_tspans)}</text>
    <text x="48" y="196" font-family="system-ui,-apple-system,Segoe UI,sans-serif" font-weight="600" font-size="{role_size}" fill="{pal['soft']}" class="fadeRole">{escape(role)}</text>
    <text x="48" y="232" font-family="system-ui,-apple-system,Segoe UI,sans-serif" font-size="{extra_size}" fill="#A1A1AA" class="fadeExtra">{escape(extra_line)}</text>
    {tag_svg}
    <rect x="44" y="356" width="520" height="48" rx="12" fill="{pal['card_bg']}" fill-opacity="0.72" stroke="{pal['accent']}" stroke-opacity="0.28"/>
    {"".join(phrase_blocks)}
    <rect x="550" y="372" width="3" height="20" rx="1.5" fill="{pal['accent']}" class="cursor"/>
  </g>

  <!-- Right Dot-Particle Portrait -->
  <g>
    <ellipse cx="{px + pw // 2}" cy="{py + ph // 2}" rx="150" ry="170" fill="url(#auroraA)"/>
    {"".join(dot_nodes)}
    <image href="{portrait['hero_webp_data_uri']}" x="{px}" y="{py}" width="{pw}" height="{ph}" preserveAspectRatio="xMidYMid meet" class="portraitImg"/>
    <g clip-path="url(#portraitClip)">
      <rect x="{px - 60}" y="{py}" width="90" height="{ph}" fill="url(#sweepGrad)" class="sweep"/>
    </g>
  </g>
</svg>'''
    return svg


def build_about_svg(config: dict[str, Any], portrait: dict[str, Any], gh: dict[str, Any]) -> str:
    pal = _theme_palette(config["theme_hex"])
    defs, bg_layers = _ambient_backdrop_defs_and_layers(pal, 540, seed=202)
    display_name = (config.get("display_name") or config["username"]).strip()
    role = (config.get("role") or "").strip()
    extra = (config.get("extra_line") or "").strip()
    username = gh["username"]

    id_name_size = _fit_font_size(display_name, 226.0, 20.0, 12.5, 0.58)
    id_role_size = _fit_font_size(role, 226.0, 13.0, 10.0, 0.52)
    id_extra_size = _fit_font_size(extra, 226.0, 11.5, 9.5, 0.52)

    # Barcode lines
    bars = []
    bx = 78
    for i in range(34):
        bw = 2 if i % 3 == 0 else (4 if i % 5 == 0 else 1.5)
        bars.append(f'<rect x="{bx}" y="420" width="{bw}" height="24" fill="{pal["bright"]}" fill-opacity="0.7"/>')
        bx += bw + (3 if i % 2 == 0 else 2)

    # Top 4 non-fork repos on the right
    repos: list[dict[str, Any]] = gh.get("top_repos") or []
    repo_cards = []
    if not repos:
        repo_cards.append(
            f'<rect x="380" y="96" width="576" height="160" rx="16" fill="{pal["card_bg"]}" stroke="{pal["accent"]}" stroke-opacity="0.25"/>'
            f'<text x="410" y="168" font-family="system-ui,sans-serif" font-size="16" fill="#E4E4E7">No public non-fork repositories found for @{escape(username)}.</text>'
            f'<text x="410" y="196" font-family="system-ui,sans-serif" font-size="12.5" fill="#A1A1AA">Create or make a repository public on GitHub to populate these cards automatically.</text>'
        )
    else:
        for idx, rp in enumerate(repos[:4]):
            col = idx % 2
            row = idx // 2
            cx = 380 + col * 296
            cy = 92 + row * 204
            rname = rp["name"]
            rname_size = _fit_font_size(rname, 240.0, 17.0, 12.5, 0.58)
            desc_lines = _wrap_fit(rp["description"], max_chars=36, max_lines=3)
            desc_svg = "".join(
                f'<text x="{cx + 20}" y="{cy + 78 + i * 19}" font-family="system-ui,sans-serif" font-size="12.5" fill="#D4D4D8">{escape(ln)}</text>'
                for i, ln in enumerate(desc_lines)
            )
            repo_cards.append(f'''
            <g class="rcard">
              <rect x="{cx}" y="{cy}" width="280" height="184" rx="16" fill="{pal['card_bg']}" fill-opacity="0.88" stroke="{pal['accent']}" stroke-opacity="0.26"/>
              <circle cx="{cx + 26}" cy="{cy + 30}" r="6" fill="{pal['accent']}"/>
              <text x="{cx + 42}" y="{cy + 35}" font-family="system-ui,sans-serif" font-weight="700" font-size="{rname_size}" fill="#FFFFFF">{escape(rname)}</text>
              {desc_svg}
              <text x="{cx + 20}" y="{cy + 162}" font-family="ui-monospace,monospace" font-size="11.5" fill="{pal['soft']}">{escape(rp['language'])}</text>
              <text x="{cx + 120}" y="{cy + 162}" font-family="ui-monospace,monospace" font-size="11.5" fill="#E4E4E7">&#9733; {rp['stars']}  &#9906; {rp['forks']}</text>
              <text x="{cx + 260}" y="{cy + 162}" text-anchor="end" font-family="ui-monospace,monospace" font-size="10.5" fill="#A1A1AA">{escape(rp['updated_at'])}</text>
            </g>
            ''')

    css = _shared_ambient_css() + """
    @keyframes swing {
      0%, 100% { transform: rotate(-1.8deg); }
      50% { transform: rotate(1.8deg); }
    }
    .lanyard { transform-origin: 190px 18px; animation: swing 5.5s ease-in-out infinite; }
    """

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="540" viewBox="0 0 1000 540" role="img" aria-label="About and featured repositories for {escape(display_name)}">
  <title>{escape(display_name)} — Identity Card &amp; Featured Repositories</title>
  <defs>
    {defs}
    <clipPath id="idClip"><rect x="52" y="88" width="276" height="388" rx="18"/></clipPath>
    <clipPath id="avatarCircle"><circle cx="190" cy="198" r="64"/></clipPath>
  </defs>
  <style>{css}</style>
  {bg_layers}

  <text x="380" y="58" font-family="ui-monospace,monospace" font-size="13" letter-spacing="3" fill="{pal['accent']}">FEATURED REPOSITORIES (PUBLIC NON-FORK)</text>

  <!-- Swinging Lanyard ID Card -->
  <g class="lanyard">
    <path d="M168 0 L185 88 M212 0 L195 88" stroke="{pal['accent']}" stroke-width="5" stroke-opacity="0.75" fill="none"/>
    <rect x="176" y="76" width="28" height="16" rx="4" fill="{pal['soft']}" fill-opacity="0.85"/>
    <rect x="52" y="88" width="276" height="388" rx="18" fill="{pal['card_bg']}" fill-opacity="0.94" stroke="{pal['accent']}" stroke-opacity="0.45" stroke-width="1.5"/>
    <g clip-path="url(#idClip)">
      <rect x="52" y="88" width="276" height="44" fill="{pal['accent']}" fill-opacity="0.16"/>
      <text x="190" y="115" text-anchor="middle" font-family="ui-monospace,monospace" font-size="11.5" letter-spacing="2.5" fill="{pal['bright']}">CREATOR ID // @{escape(username)}</text>
      <circle cx="190" cy="198" r="68" fill="{pal['accent']}" fill-opacity="0.18" stroke="{pal['accent']}" stroke-opacity="0.55" stroke-width="2"/>
      <image href="{portrait['face_webp_data_uri']}" x="124" y="132" width="132" height="132" clip-path="url(#avatarCircle)" preserveAspectRatio="xMidYMid slice"/>
      <text x="190" y="298" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="700" font-size="{id_name_size}" fill="#FFFFFF">{escape(display_name)}</text>
      <text x="190" y="328" text-anchor="middle" font-family="system-ui,sans-serif" font-size="{id_role_size}" fill="{pal['soft']}">{escape(role)}</text>
      <text x="190" y="354" text-anchor="middle" font-family="system-ui,sans-serif" font-size="{id_extra_size}" fill="#A1A1AA">{escape(extra)}</text>
      <line x1="76" y1="396" x2="304" y2="396" stroke="{pal['accent']}" stroke-opacity="0.25"/>
      {"".join(bars)}
    </g>
  </g>

  {"".join(repo_cards)}
</svg>'''


def _line_chart_svg(
    *,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    series: list[dict[str, Any]],
    stroke_color: str,
    pal: dict[str, str],
    unavailable_msg: str | None = None,
) -> str:
    header = (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{pal["card_bg"]}" fill-opacity="0.88" stroke="{pal["accent"]}" stroke-opacity="0.24"/>'
        f'<text x="{x + 20}" y="{y + 30}" font-family="ui-monospace,monospace" font-size="12.5" fill="{pal["bright"]}">{escape(title)}</text>'
    )
    if unavailable_msg or not series:
        msg = unavailable_msg or "Unavailable from current GitHub API response"
        return (
            header
            + f'<text x="{x + w // 2}" y="{y + h // 2 + 6}" text-anchor="middle" font-family="system-ui,sans-serif" font-size="13" fill="#A1A1AA">{escape(msg)}</text>'
        )

    px0, py0 = x + 28, y + 50
    pw, ph = w - 56, h - 82
    vals = [float(p["count"]) for p in series]
    vmax = max(1.0, max(vals))
    pts = []
    for idx, v in enumerate(vals):
        px = px0 + (idx / max(1, len(vals) - 1)) * pw
        py = py0 + ph - (v / vmax) * ph
        pts.append(f"{px:.1f},{py:.1f}")
    poly = " ".join(pts)
    grid = "".join(
        f'<line x1="{px0}" y1="{py0 + int(ph * g)}" x2="{px0 + pw}" y2="{py0 + int(ph * g)}" stroke="#FFFFFF" stroke-opacity="0.06"/>'
        for g in (0.0, 0.33, 0.66, 1.0)
    )
    return (
        header
        + grid
        + f'<polyline points="{poly}" fill="none" stroke="{stroke_color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" class="drawLine"/>'
        + f'<text x="{px0}" y="{y + h - 14}" font-family="ui-monospace,monospace" font-size="10.5" fill="#A1A1AA">{escape(series[0]["date"])}</text>'
        + f'<text x="{px0 + pw}" y="{y + h - 14}" text-anchor="end" font-family="ui-monospace,monospace" font-size="10.5" fill="#A1A1AA">{escape(series[-1]["date"])} (peak: {int(max(vals))})</text>'
    )


def _donut_chart_svg(
    *,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    items: list[tuple[str, int]],
    pal: dict[str, str],
    unavailable_msg: str,
) -> str:
    header = (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{pal["card_bg"]}" fill-opacity="0.88" stroke="{pal["accent"]}" stroke-opacity="0.24"/>'
        f'<text x="{x + 20}" y="{y + 30}" font-family="ui-monospace,monospace" font-size="12.5" fill="{pal["bright"]}">{escape(title)}</text>'
    )
    total = sum(v for _, v in items)
    if not items or total <= 0:
        return (
            header
            + f'<text x="{x + w // 2}" y="{y + h // 2 + 6}" text-anchor="middle" font-family="system-ui,sans-serif" font-size="13" fill="#A1A1AA">{escape(unavailable_msg)}</text>'
        )

    # Group into top 3 color-blind-safe slices (+ Other rolled into 3rd color if >3)
    top3 = items[:3]
    cx, cy, r = x + 105, y + 126, 56
    circ = 2 * math.pi * r
    arcs = []
    legend = []
    offset = 0.0
    for idx, (label, val) in enumerate(top3):
        frac = val / total
        seg_len = frac * circ
        col = CB_SAFE_COLORS[idx % len(CB_SAFE_COLORS)]
        arcs.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="20" '
            f'stroke-dasharray="{seg_len:.2f} {circ:.2f}" stroke-dashoffset="-{offset:.2f}" transform="rotate(-90 {cx} {cy})"/>'
        )
        offset += seg_len
        pct = round(frac * 100, 1)
        ly = y + 86 + idx * 36
        short_lbl = label if len(label) <= 18 else label[:15] + "..."
        legend.append(
            f'<circle cx="{x + 204}" cy="{ly - 4}" r="6" fill="{col}"/>'
            f'<text x="{x + 218}" y="{ly}" font-family="system-ui,sans-serif" font-size="12.5" fill="#E4E4E7">{escape(short_lbl)} ({pct}%)</text>'
        )
    return header + "".join(arcs) + "".join(legend)


def build_stats_svg(config: dict[str, Any], gh: dict[str, Any]) -> str:
    pal = _theme_palette(config["theme_hex"])
    defs, bg_layers = _ambient_backdrop_defs_and_layers(pal, 680, seed=303)
    m = gh["metrics"]
    contrib_txt = str(m["contributions_last_year"]) if m["contributions_last_year"] is not None else "Unavailable"
    contrib_sub = "Last 365 days" if m["contributions_last_year"] is not None else "Requires GITHUB_TOKEN"

    tiles = [
        ("TOTAL STARS", str(m["total_stars"]), "Owned non-fork repos"),
        ("TOTAL FORKS", str(m["total_forks"]), "Owned non-fork repos"),
        ("FOLLOWERS", str(m["followers"]), f"@{gh['username']}"),
        ("CONTRIBUTIONS", contrib_txt, contrib_sub),
        ("PUBLIC REPOS", str(m["public_repos"]), f"{m['owned_non_fork_repos']} non-fork owned"),
    ]
    tile_nodes = []
    for idx, (lbl, val, sub) in enumerate(tiles):
        tx = 42 + idx * 186
        v_size = _fit_font_size(val, 148.0, 28.0, 14.0, 0.62)
        tile_nodes.append(f'''
        <rect x="{tx}" y="76" width="172" height="106" rx="14" fill="{pal['card_bg']}" fill-opacity="0.92" stroke="{pal['accent']}" stroke-opacity="0.28"/>
        <text x="{tx + 16}" y="102" font-family="ui-monospace,monospace" font-size="10.5" letter-spacing="1.5" fill="{pal['soft']}">{escape(lbl)}</text>
        <text x="{tx + 16}" y="142" font-family="system-ui,sans-serif" font-weight="800" font-size="{v_size}" fill="#FFFFFF">{escape(val)}</text>
        <text x="{tx + 16}" y="166" font-family="system-ui,sans-serif" font-size="11" fill="#A1A1AA">{escape(sub)}</text>
        ''')

    act_title = (
        "DAILY CONTRIBUTIONS (LAST 30 DAYS)"
        if gh.get("daily_30d_source") == "graphql_contributions"
        else "PUBLIC ACTIVITY EVENTS (LAST 30 DAYS — REST)"
    )
    chart1 = _line_chart_svg(
        x=42, y=204, w=446, h=208,
        title=act_title,
        series=gh.get("daily_30d") or [],
        stroke_color=CB_SAFE_COLORS[0],
        pal=pal,
        unavailable_msg=None if gh.get("daily_30d") else "Public activity unavailable",
    )
    chart2 = _line_chart_svg(
        x=512, y=204, w=446, h=208,
        title="CUMULATIVE FORKS (LAST 30 DAYS)",
        series=gh.get("forks_series_30d") or [],
        stroke_color=CB_SAFE_COLORS[1],
        pal=pal,
        unavailable_msg=None if gh.get("forks_series_available") else "Unavailable (no forks or timestamp history)",
    )

    donut1 = _donut_chart_svg(
        x=42, y=432, w=446, h=212,
        title="LANGUAGES BY BYTES",
        items=gh.get("languages_by_bytes") or [],
        pal=pal,
        unavailable_msg="Unavailable (no repository language bytes)",
    )
    stars_items = [(r["name"], int(r["value"])) for r in (gh.get("stars_by_repo") or [])]
    donut2 = _donut_chart_svg(
        x=512, y=432, w=446, h=212,
        title="STARS BY REPOSITORY",
        items=stars_items,
        pal=pal,
        unavailable_msg="Unavailable (0 repository stars yet)",
    )

    css = _shared_ambient_css() + """
    @keyframes drawIn {
      from { stroke-dashoffset: 900; }
      to { stroke-dashoffset: 0; }
    }
    .drawLine { stroke-dasharray: 900; animation: drawIn 2.2s ease-out forwards; }
    """

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="680" viewBox="0 0 1000 680" role="img" aria-label="GitHub statistics dashboard for {escape(gh['username'])}">
  <title>@{escape(gh['username'])} — Real GitHub Statistics</title>
  <defs>{defs}</defs>
  <style>{css}</style>
  {bg_layers}
  <text x="42" y="50" font-family="ui-monospace,monospace" font-size="13" letter-spacing="3" fill="{pal['accent']}">GITHUB ANALYTICS // REAL DATA ({escape(gh['api_mode'].upper())})</text>
  {"".join(tile_nodes)}
  {chart1}
  {chart2}
  {donut1}
  {donut2}
</svg>'''


def build_divider_svg(config: dict[str, Any]) -> str:
    pal = _theme_palette(config["theme_hex"])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="40" viewBox="0 0 1000 40" role="img" aria-label="Section divider">
  <title>Section Divider</title>
  <defs>
    <linearGradient id="divG" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{pal['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{pal['accent']}" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="{pal['accent']}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect x="40" y="19" width="920" height="2" rx="1" fill="url(#divG)"/>
  <circle cx="500" cy="20" r="4" fill="{pal['bright']}"/>
</svg>'''


def build_footer_svg(config: dict[str, Any], gh: dict[str, Any]) -> str:
    pal = _theme_palette(config["theme_hex"])
    defs, bg_layers = _ambient_backdrop_defs_and_layers(pal, 110, seed=404)
    display_name = (config.get("display_name") or gh["username"]).strip()
    fetched = (gh.get("fetched_at") or "")[:19].replace("T", " ") + " UTC"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="110" viewBox="0 0 1000 110" role="img" aria-label="Profile footer">
  <title>@{escape(gh['username'])} — Footer</title>
  <defs>{defs}</defs>
  <style>{_shared_ambient_css()}</style>
  {bg_layers}
  <text x="500" y="48" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="600" font-size="16" fill="#FFFFFF">{escape(display_name)} &#8226; @{escape(gh['username'])}</text>
  <text x="500" y="76" text-anchor="middle" font-family="ui-monospace,monospace" font-size="11.5" fill="{pal['soft']}">Generated locally by MUVORN GitHub Profile Studio &#8226; Data snapshot: {escape(fetched)}</text>
</svg>'''


def build_readme_markdown(config: dict[str, Any], gh: dict[str, Any]) -> str:
    display_name = (config.get("display_name") or gh["username"]).strip()
    links: list[dict[str, str]] = config.get("links") or []
    theme_hex_no_hash = config["theme_hex"].lstrip("#")

    badges = []
    for lk in links:
        lbl = (lk.get("label") or "").strip()
        url = (lk.get("url") or "").strip()
        if lbl and url:
            badges.append(
                f"[![{lbl}](https://img.shields.io/badge/{quote(lbl)}-{theme_hex_no_hash}?style=for-the-badge)]({url})"
            )
    badges_block = ("\n<p align=\"center\">\n\n" + " ".join(badges) + "\n\n</p>\n") if badges else ""

    return (
        f'<p align="center">\n'
        f'  <img src="assets/hero.svg" width="100%" alt="{escape(display_name)} Animated Hero" />\n'
        f'</p>\n'
        f'{badges_block}\n'
        f'<p align="center">\n'
        f'  <img src="assets/divider.svg" width="100%" alt="Divider" />\n'
        f'</p>\n\n'
        f'<p align="center">\n'
        f'  <img src="assets/about.svg" width="100%" alt="{escape(display_name)} ID Card and Repositories" />\n'
        f'</p>\n\n'
        f'<p align="center">\n'
        f'  <img src="assets/divider.svg" width="100%" alt="Divider" />\n'
        f'</p>\n\n'
        f'<p align="center">\n'
        f'  <img src="assets/stats.svg" width="100%" alt="{escape(display_name)} GitHub Stats" />\n'
        f'</p>\n\n'
        f'<p align="center">\n'
        f'  <img src="assets/footer.svg" width="100%" alt="Profile Footer" />\n'
        f'</p>\n'
    )
