"""Automated validation checks for GitHub Profile Studio SVGs and README bundle."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

MAX_SVG_BYTES = 2_500_000
FORBIDDEN_SVG_PATTERNS = [
    (re.compile(r"<script\b", re.I), "Contains <script> tag"),
    (re.compile(r"<animate(?:Transform|Motion|Color)?\b", re.I), "Contains SMIL <animate> tag"),
    (re.compile(r'(?:href|xlink:href)\s*=\s*["\']https?://', re.I), "Contains external http(s) href"),
    (re.compile(r"url\(\s*['\"]?https?://", re.I), "Contains external http(s) url()"),
]


def validate_profile_bundle(bundle_dir: Path, display_name: str) -> dict[str, Any]:
    """Validate XML integrity, security rules, file sizes, hero dot count, tspans, and README asset refs."""
    checks: list[dict[str, Any]] = []
    all_passed = True

    svg_files = sorted((bundle_dir / "assets").glob("*.svg"))
    if not svg_files:
        return {"passed": False, "checks": [{"name": "SVG files exist", "passed": False, "detail": "No SVGs found"}]}

    for svg_path in svg_files:
        raw = svg_path.read_text(encoding="utf-8")
        size = svg_path.stat().st_size

        # 1. XML parse
        xml_ok = True
        xml_err = ""
        try:
            root = ET.fromstring(raw)
        except ET.ParseError as exc:
            xml_ok = False
            xml_err = str(exc)
            root = None
        checks.append({
            "name": f"{svg_path.name}: valid XML",
            "passed": xml_ok,
            "detail": "OK" if xml_ok else xml_err,
        })
        if not xml_ok:
            all_passed = False

        # 2. Size < 2.5 MB
        size_ok = size < MAX_SVG_BYTES
        checks.append({
            "name": f"{svg_path.name}: under 2.5 MB",
            "passed": size_ok,
            "detail": f"{round(size / 1024, 1)} KB",
        })
        if not size_ok:
            all_passed = False

        # 3. Forbidden tags/URLs
        bad = [msg for pat, msg in FORBIDDEN_SVG_PATTERNS if pat.search(raw)]
        sec_ok = len(bad) == 0
        checks.append({
            "name": f"{svg_path.name}: no <animate>/<script>/external URLs",
            "passed": sec_ok,
            "detail": "Clean" if sec_ok else "; ".join(bad),
        })
        if not sec_ok:
            all_passed = False

        # 4. Hero-specific checks
        if svg_path.name == "hero.svg" and root is not None:
            ns = "{http://www.w3.org/2000/svg}"
            dot_circles = [el for el in root.iter(f"{ns}circle") if el.attrib.get("class") == "pd"]
            dots_ok = len(dot_circles) >= 3000
            checks.append({
                "name": "hero.svg: >= 3,000 intro dot circles",
                "passed": dots_ok,
                "detail": f"{len(dot_circles)} dots",
            })
            if not dots_ok:
                all_passed = False

            tspans = [el for el in root.iter(f"{ns}tspan") if el.attrib.get("class") == "ch"]
            expected_len = len((display_name or "").strip())
            tspan_ok = len(tspans) == expected_len and expected_len > 0
            checks.append({
                "name": "hero.svg: one <tspan> per character of name",
                "passed": tspan_ok,
                "detail": f"{len(tspans)}/{expected_len} characters",
            })
            if not tspan_ok:
                all_passed = False

    # 5. README image references exist on disk
    readme_path = bundle_dir / "README.md"
    readme_ok = readme_path.exists()
    missing_imgs: list[str] = []
    if readme_ok:
        txt = readme_path.read_text(encoding="utf-8")
        for match in re.findall(r'src="([^"]+)"', txt):
            if not (bundle_dir / match).exists():
                missing_imgs.append(match)
        readme_ok = len(missing_imgs) == 0
    checks.append({
        "name": "README.md: all referenced assets exist",
        "passed": readme_ok,
        "detail": "All assets present" if readme_ok else f"Missing: {', '.join(missing_imgs)}",
    })
    if not readme_ok:
        all_passed = False

    return {"passed": all_passed, "checks": checks}
