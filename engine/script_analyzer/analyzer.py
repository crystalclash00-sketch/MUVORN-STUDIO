"""Rule-based and story-context-aware script parser that preserves original dialogue."""

from __future__ import annotations

import re
from typing import Any

SCENE_HEADING_RE = re.compile(
    r"^(?:(?:#{1,3}\s*)?(?:SCENE|SC\.?)\s*(\d+)?\s*[:\-–—]?\s*(.*)|((?:INT\.|EXT\.|INT\./EXT\.|I/E\.)\s+.+))$",
    re.IGNORECASE,
)
DIALOGUE_COLON_RE = re.compile(r"^([A-Za-z][A-Za-z0-9 _'.-]{0,28}?)(?:\s*\(([^)]+)\))?\s*:\s*(.+)$")
EMOTION_KEYWORDS = {
    "excited": ["!", "amazing", "incredible", "wow", "finally", "hurry", "quick"],
    "happy": ["smile", "laugh", "glad", "wonderful", "haha", "yay", "happy", "bright"],
    "sad": ["sorry", "tears", "cry", "miss", "lost", "alone", "sigh", "sad"],
    "angry": ["stop!", "never!", "enough", "furious", "shout", "yell", "angry", "liar"],
    "mysterious": ["secret", "mysterious", "whisper", "shadow", "strange", "letter", "key", "hidden", "basement", "?"],
    "serious": ["must", "warning", "danger", "listen", "important", "truth", "mission"],
    "calm": ["peace", "quiet", "breath", "gentle", "softly", "morning"],
}
MUSIC_MOOD_KEYWORDS = {
    "mysterious": ["mystery", "mysterious", "secret", "basement", "shadow", "strange", "letter", "key", "night", "fog"],
    "tense": ["danger", "chase", "run", "locked", "dark", "alarm", "storm", "threat"],
    "upbeat": ["festival", "party", "morning", "town square", "bright", "dance", "adventure"],
    "melancholy": ["rain", "goodbye", "empty", "sad", "memory", "tears", "winter"],
    "epic": ["castle", "kingdom", "battle", "dragon", "portal", "sky", "hero"],
    "warm": ["home", "cafe", "tea", "friend", "kitchen", "sunset", "garden"],
}


def _infer_emotion(text: str, hint: str | None = None) -> str:
    if hint:
        h = hint.lower().strip()
        for emo in ("happy", "sad", "excited", "calm", "serious", "angry", "mysterious"):
            if emo in h:
                return emo
        if "whisper" in h or "nervous" in h or "curious" in h:
            return "mysterious"
        if "shout" in h or "mad" in h:
            return "angry"
    low = text.lower()
    scores: dict[str, int] = {}
    for emo, kws in EMOTION_KEYWORDS.items():
        scores[emo] = sum(1 for kw in kws if kw in low)
    best = max(scores.items(), key=lambda kv: kv[1])
    if best[1] > 0:
        return best[0]
    if text.strip().endswith("?"):
        return "mysterious"
    if text.strip().endswith("!"):
        return "excited"
    return "calm"


def _infer_music_mood(text: str) -> str:
    low = text.lower()
    best_mood = "ambient"
    best_score = 0
    for mood, kws in MUSIC_MOOD_KEYWORDS.items():
        s = sum(1 for kw in kws if kw in low)
        if s > best_score:
            best_score = s
            best_mood = mood
    return best_mood


def _estimate_duration(dialogue_lines: list[dict[str, Any]], narration: str, actions: list[str]) -> float:
    words = sum(len(d["text"].split()) for d in dialogue_lines) + len(narration.split())
    speech_secs = max(0.0, words / 2.2) + len(dialogue_lines) * 0.65
    action_secs = max(2.0, len(actions) * 1.4)
    return round(max(4.0, speech_secs + (1.5 if actions else 0.5), action_secs), 1)


def _suggest_cameras(dialogue_lines: list[dict[str, Any]], actions: list[str], location: str) -> list[str]:
    shots = [f"Wide establishing shot of {location or 'the scene'}"]
    if dialogue_lines:
        shots.append("Medium character shot alternating between speakers")
    action_blob = " ".join(actions).lower()
    if any(k in action_blob for k in ("letter", "key", "note", "book", "hand", "eyes", "door", "close")):
        shots.append("Close-up on key story object / emotional reaction")
    elif len(dialogue_lines) >= 2:
        shots.append("Close-up reaction shot")
    return shots


def _extract_location_and_title(heading_match: re.Match[str], fallback_idx: int) -> tuple[int, str, str]:
    num_str, rest, int_ext = heading_match.groups()
    scene_num = int(num_str) if num_str and num_str.isdigit() else fallback_idx
    if int_ext:
        cleaned = re.sub(r"^(?:INT\.|EXT\.|INT\./EXT\.|I/E\.)\s*", "", int_ext, flags=re.I).strip()
        parts = [p.strip() for p in re.split(r"\s+[-–—]\s+", cleaned) if p.strip()]
        location = parts[0].title() if parts else cleaned.title()
        title = cleaned.title()
        return scene_num, title, location
    rest = (rest or "").strip()
    if not rest:
        return scene_num, f"Scene {scene_num:02d}", "Unspecified Location"
    # e.g. "Town Square - Morning" or "The Mysterious Letter"
    parts = [p.strip() for p in re.split(r"\s+[-–—|]\s+", rest) if p.strip()]
    location = parts[0] if parts else rest
    return scene_num, rest, location


def analyze_script(script_text: str, known_characters: list[str] | None = None) -> dict[str, Any]:
    """Parse a raw script (TXT/MD/screenplay) into a structured scene breakdown without altering dialogue."""
    lines = script_text.replace("\r\n", "\n").split("\n")
    known_map = {c.lower(): c for c in (known_characters or [])}

    scenes: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    all_characters: list[str] = []
    all_locations: list[str] = []

    def _start_scene(num: int, title: str, location: str, env_desc: str = "") -> dict[str, Any]:
        return {
            "scene_number": num,
            "title": title,
            "location": location,
            "environment_description": env_desc,
            "characters": [],
            "actions": [],
            "dialogue": [],
            "narration_lines": [],
            "camera_suggestions": [],
            "transition": "fade" if num == 1 else "cut",
            "music_suggestion": "ambient",
        }

    def _finalize_scene(sc: dict[str, Any]) -> dict[str, Any]:
        narration = " ".join(sc["narration_lines"]).strip()
        actions_text = " ".join(sc["actions"]).strip()
        combined_context = f"{sc['title']} {sc['location']} {sc['environment_description']} {actions_text} {narration} " + " ".join(
            d["text"] for d in sc["dialogue"]
        )
        music_mood = _infer_music_mood(combined_context)
        cameras = _suggest_cameras(sc["dialogue"], sc["actions"], sc["location"])
        duration = _estimate_duration(sc["dialogue"], narration, sc["actions"])

        if sc["location"] and sc["location"] not in all_locations:
            all_locations.append(sc["location"])
        for c in sc["characters"]:
            if c not in all_characters:
                all_characters.append(c)

        return {
            "scene_number": sc["scene_number"],
            "title": sc["title"],
            "location": sc["location"],
            "environment_description": sc["environment_description"] or f"{sc['location']} — atmospheric animated setting",
            "characters": sc["characters"],
            "actions": actions_text or "Characters interact in the scene.",
            "dialogue": sc["dialogue"],
            "narration": narration,
            "camera_suggestions": cameras,
            "camera_settings": {
                "shots": cameras,
                "framing": "medium" if sc["dialogue"] else "wide",
                "movement": "slow_push",
            },
            "transition_settings": {"type": sc["transition"], "duration": 0.5},
            "music_suggestion": music_mood,
            "audio_settings": {
                "bgm_mood": music_mood,
                "bgm_volume": 0.22,
                "ambience": sc["location"].lower() if sc["location"] else "ambient",
            },
            "duration": duration,
            "visual_note": "Use approved Character Bible reference assets.",
        }

    pending_speaker: str | None = None
    pending_emotion: str | None = None

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            pending_speaker = None
            pending_emotion = None
            continue

        # Skip pure markdown horizontal rules
        if re.match(r"^[-*_]{3,}$", line):
            continue

        # Check explicit metadata tags inside a scene: Location:, Camera:, Transition:, Music:
        meta_match = re.match(r"^(Location|Setting|Environment|Camera|Transition|Music|Action)\s*:\s*(.+)$", line, re.I)
        if meta_match:
            key, val = meta_match.group(1).lower(), meta_match.group(2).strip()
            if current is None:
                current = _start_scene(1, "Scene 01", val if key in ("location", "setting") else "Main Setting")
            if key in ("location", "setting"):
                current["location"] = val
            elif key == "environment":
                current["environment_description"] = val
            elif key == "transition":
                current["transition"] = val.lower()
            elif key == "music":
                current["music_suggestion"] = val.lower()
            elif key == "action":
                current["actions"].append(val)
            elif key == "camera":
                current["camera_suggestions"].append(val)
            pending_speaker = None
            continue

        # Check scene headings
        hm = SCENE_HEADING_RE.match(line)
        if hm:
            if current is not None:
                scenes.append(_finalize_scene(current))
            num, title, loc = _extract_location_and_title(hm, len(scenes) + 1)
            current = _start_scene(num, title, loc)
            pending_speaker = None
            continue

        # Markdown title at very top (# Episode Title) before any scene
        if line.startswith("#") and current is None:
            continue

        # Ensure a scene exists if user pasted raw dialogue/action without a heading
        if current is None:
            current = _start_scene(1, "Opening Scene", "Town Square")

        # Check centered screenplay-style ALL CAPS speaker line (e.g., "ALEX" or "ALEX (whispering)")
        cap_speaker = re.match(r"^([A-Z][A-Z0-9 _'.-]{1,24})(?:\s*\(([^)]+)\))?$", line)
        if cap_speaker and len(line.split()) <= 4 and not line.endswith("."):
            sp = cap_speaker.group(1).strip().title()
            if sp in ("Fade In", "Fade Out", "Cut To"):
                current["transition"] = "fade" if "fade" in sp.lower() else "cut"
                continue
            pending_speaker = known_map.get(sp.lower(), sp)
            pending_emotion = cap_speaker.group(2)
            continue

        if pending_speaker and not DIALOGUE_COLON_RE.match(line) and not line.startswith("("):
            if pending_speaker.upper() in ("NARRATOR", "NARRATION", "VOICEOVER", "VO"):
                current["narration_lines"].append(line)
            else:
                if pending_speaker not in current["characters"]:
                    current["characters"].append(pending_speaker)
                current["dialogue"].append({
                    "speaker": pending_speaker,
                    "text": line,
                    "emotion": _infer_emotion(line, pending_emotion),
                })
            pending_speaker = None
            pending_emotion = None
            continue

        # Check "Speaker: Dialogue" format
        dm = DIALOGUE_COLON_RE.match(line)
        if dm:
            raw_sp = dm.group(1).strip()
            emo_hint = dm.group(2)
            text = dm.group(3).strip()
            sp_upper = raw_sp.upper()
            if sp_upper in ("NARRATOR", "NARRATION", "VOICEOVER", "VO"):
                current["narration_lines"].append(text)
            elif sp_upper in ("CHARACTERS", "CAST"):
                for c in [x.strip() for x in text.split(",") if x.strip()]:
                    canon = known_map.get(c.lower(), c)
                    if canon not in current["characters"]:
                        current["characters"].append(canon)
            elif sp_upper in ("VISUAL", "AUDIO", "SFX", "NOTE"):
                current["actions"].append(f"{raw_sp}: {text}")
            else:
                canon = known_map.get(raw_sp.lower(), raw_sp)
                if canon not in current["characters"]:
                    current["characters"].append(canon)
                current["dialogue"].append({
                    "speaker": canon,
                    "text": text,
                    "emotion": _infer_emotion(text, emo_hint),
                })
            continue

        # Otherwise treat as action / environment description
        cleaned_action = line.strip("*_ ")
        if cleaned_action.startswith("(") and cleaned_action.endswith(")"):
            cleaned_action = cleaned_action[1:-1].strip()
        if cleaned_action:
            current["actions"].append(cleaned_action)
            if not current["environment_description"] and any(
                w in cleaned_action.lower() for w in ("sun", "night", "rain", "square", "room", "forest", "street", "sky", "lights", "old")
            ):
                current["environment_description"] = cleaned_action
            # Detect any known character names mentioned in action
            for low_name, canon in known_map.items():
                if re.search(rf"\b{re.escape(low_name)}\b", cleaned_action, re.I):
                    if canon not in current["characters"]:
                        current["characters"].append(canon)

    if current is not None:
        scenes.append(_finalize_scene(current))

    return {
        "scene_count": len(scenes),
        "characters_detected": all_characters,
        "locations_detected": all_locations,
        "total_estimated_duration": round(sum(s["duration"] for s in scenes), 1),
        "scenes": scenes,
    }
