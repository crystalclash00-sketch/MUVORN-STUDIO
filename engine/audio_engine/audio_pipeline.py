"""FFmpeg audio mixing, procedural BGM/SFX synthesis, loudness normalization, and SRT generation."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from backend.config import ASSETS_DIR, FFMPEG_BIN


def ensure_builtin_bgm(mood: str = "mysterious", duration: float = 12.0) -> Path:
    """Generate a clean, royalty-free ambient musical bed locally if not cached."""
    bgm_dir = ASSETS_DIR / "bgm"
    bgm_dir.mkdir(parents=True, exist_ok=True)
    safe_mood = "".join(c for c in mood.lower() if c.isalnum()) or "ambient"
    out = bgm_dir / f"muvorn_{safe_mood}.wav"
    if out.exists() and out.stat().st_size > 1000:
        return out

    sr = 24000
    n = int(sr * duration)
    t = np.linspace(0.0, duration, n, endpoint=False)

    chords = {
        "mysterious": [220.0, 261.63, 329.63, 415.30],
        "tense": [146.83, 174.61, 207.65, 293.66],
        "upbeat": [261.63, 329.63, 392.00, 523.25],
        "warm": [196.00, 246.94, 293.66, 392.00],
        "melancholy": [174.61, 207.65, 261.63, 349.23],
        "epic": [130.81, 196.00, 261.63, 392.00],
        "ambient": [196.00, 261.63, 293.66, 392.00],
    }
    freqs = chords.get(safe_mood, chords["ambient"])
    sig = np.zeros(n, dtype=np.float32)
    for idx, f in enumerate(freqs):
        lfo = 0.5 + 0.5 * np.sin(2 * np.pi * (0.18 + idx * 0.07) * t)
        sig += (0.06 / len(freqs)) * lfo * np.sin(2 * np.pi * f * t)
        # Soft harmonic shimmer
        sig += (0.015 / len(freqs)) * lfo * np.sin(2 * np.pi * (f * 2.0) * t)

    # Fade in/out
    fade = min(n // 4, int(sr * 1.0))
    sig[:fade] *= np.linspace(0.0, 1.0, fade)
    sig[-fade:] *= np.linspace(1.0, 0.0, fade)
    sf.write(str(out), sig.astype(np.float32), sr)
    return out


def ensure_builtin_sfx(name: str = "chime") -> Path:
    """Generate simple local SFX WAVs (chime, whoosh, footsteps)."""
    sfx_dir = ASSETS_DIR / "sfx"
    sfx_dir.mkdir(parents=True, exist_ok=True)
    safe = "".join(c for c in name.lower() if c.isalnum()) or "chime"
    out = sfx_dir / f"sfx_{safe}.wav"
    if out.exists() and out.stat().st_size > 500:
        return out

    sr = 24000
    dur = 0.8
    t = np.linspace(0.0, dur, int(sr * dur), endpoint=False)
    if "whoosh" in safe:
        rng = np.random.default_rng(42)
        noise = rng.normal(0, 0.15, len(t)).astype(np.float32)
        env = np.sin(np.pi * t / dur) ** 2
        sig = noise * env
    else:
        sig = 0.18 * np.exp(-4.5 * t) * (np.sin(2 * np.pi * 660 * t) + 0.5 * np.sin(2 * np.pi * 990 * t))
    sf.write(str(out), sig.astype(np.float32), sr)
    return out


def _format_srt_ts(seconds: float) -> str:
    ms = int(round(max(0.0, seconds) * 1000))
    hrs = ms // 3_600_000
    ms %= 3_600_000
    mins = ms // 60_000
    ms %= 60_000
    secs = ms // 1000
    ms %= 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def write_srt_subtitles(entries: list[dict[str, Any]], srt_path: Path) -> Path:
    srt_path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for idx, entry in enumerate(entries, start=1):
        lines.append(str(idx))
        lines.append(f"{_format_srt_ts(entry['start'])} --> {_format_srt_ts(entry['end'])}")
        speaker = entry.get("speaker")
        text = entry["text"]
        lines.append(f"{speaker}: {text}" if speaker else text)
        lines.append("")
    srt_path.write_text("\n".join(lines), encoding="utf-8")
    return srt_path


def mix_scene_audio(
    *,
    output_wav: Path,
    duration: float,
    speech_segments: list[dict[str, Any]],
    bgm_path: Path | None = None,
    bgm_volume: float = 0.22,
    normalize: bool = True,
) -> Path:
    """Mix delayed dialogue/narration WAVs with background music and normalize using FFmpeg."""
    if not FFMPEG_BIN:
        raise RuntimeError("FFmpeg not found for audio mixing.")

    output_wav.parent.mkdir(parents=True, exist_ok=True)
    inputs: list[str] = ["-f", "lavfi", "-t", f"{duration:.3f}", "-i", "anullsrc=r=24000:cl=stereo"]
    filter_parts: list[str] = ["[0:a]volume=1.0[base]"]
    mix_labels: list[str] = ["[base]"]
    idx = 1

    if bgm_path and bgm_path.exists():
        inputs.extend(["-stream_loop", "-1", "-t", f"{duration:.3f}", "-i", str(bgm_path)])
        filter_parts.append(f"[{idx}:a]aresample=24000,aformat=channel_layouts=stereo,volume={bgm_volume:.2f}[bgm]")
        mix_labels.append("[bgm]")
        idx += 1

    for seg in speech_segments:
        ap = Path(seg["audio_path"])
        if not ap.exists():
            continue
        delay_ms = max(0, int(round(float(seg["start"]) * 1000)))
        vol = float(seg.get("volume", 1.0))
        inputs.extend(["-i", str(ap)])
        lbl = f"[sp{idx}]"
        filter_parts.append(
            f"[{idx}:a]aresample=24000,aformat=channel_layouts=stereo,adelay={delay_ms}|{delay_ms},volume={vol:.2f}{lbl}"
        )
        mix_labels.append(lbl)
        idx += 1

    norm_chain = ",loudnorm=I=-16:TP=-1.5:LRA=11" if normalize else ""
    filter_parts.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0{norm_chain}[out]"
    )

    cmd = [
        FFMPEG_BIN,
        "-y",
        *inputs,
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        "[out]",
        "-ar",
        "24000",
        "-ac",
        "2",
        "-t",
        f"{duration:.3f}",
        str(output_wav),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg audio mix failed: {res.stderr[-400:]}")
    return output_wav


def mux_video_and_audio(video_mp4: Path, audio_wav: Path, output_mp4: Path) -> Path:
    """Combine silent animated video MP4 with mixed scene audio WAV."""
    if not FFMPEG_BIN:
        raise RuntimeError("FFmpeg not found.")
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        FFMPEG_BIN,
        "-y",
        "-i", str(video_mp4),
        "-i", str(audio_wav),
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(output_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg mux failed: {res.stderr[-400:]}")
    return output_mp4
