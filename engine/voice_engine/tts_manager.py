"""Multi-backend local TTS manager (Piper ONNX, Kokoro ONNX, Windows SAPI5, plus DSP)."""

from __future__ import annotations

import platform
import re
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from backend.config import MODELS_DIR
from engine.voice_engine.emotion_dsp import apply_voice_dsp
from engine.voice_engine.voicestudio_client import discover as discover_voicestudio, synthesize as synthesize_voicestudio

# Basic Bengali Unicode to phonetic Latin map so SAPI5 can still speak Bengali script if no bn_BD Piper model is installed
_BN_CHAR_MAP = {
    "অ": "o", "আ": "aa", "ই": "i", "ঈ": "ee", "উ": "u", "ঊ": "oo", "ঋ": "ri",
    "এ": "e", "ঐ": "oi", "ও": "o", "ঔ": "ou",
    "ক": "k", "খ": "kh", "গ": "g", "ঘ": "gh", "ঙ": "ng",
    "চ": "ch", "ছ": "chh", "জ": "j", "ঝ": "jh", "ঞ": "n",
    "ট": "t", "ঠ": "th", "ড": "d", "ঢ": "dh", "ণ": "n",
    "ত": "t", "থ": "th", "দ": "d", "ধ": "dh", "ন": "n",
    "প": "p", "ফ": "ph", "ব": "b", "ভ": "bh", "ম": "m",
    "য": "j", "র": "r", "ল": "l", "শ": "sh", "ষ": "sh", "স": "s", "হ": "h",
    "ড়": "r", "ঢ়": "rh", "য়": "y", "ৎ": "t", "ং": "ng", "ঃ": "h", "ঁ": "n",
    "া": "a", "ি": "i", "ী": "ee", "ু": "u", "ূ": "oo", "ৃ": "ri",
    "ে": "e", "ৈ": "oi", "ো": "o", "ৌ": "ou", "্": "",
    "।": ".",
}


def transliterate_bangla_to_phonetic(text: str) -> str:
    if not any("\u0980" <= ch <= "\u09FF" for ch in text):
        return text
    out: list[str] = []
    for ch in text:
        out.append(_BN_CHAR_MAP.get(ch, ch))
    return "".join(out)


def apply_pronunciation_map(text: str, pronunciation: dict[str, str] | None) -> str:
    if not pronunciation:
        return text
    res = text
    for word, repl in pronunciation.items():
        if word and repl:
            res = re.sub(rf"\b{re.escape(word)}\b", repl, res, flags=re.IGNORECASE)
    return res


def list_available_voices() -> dict[str, Any]:
    """Discover actually installed local TTS engines and voices."""
    sapi_voices: list[dict[str, str]] = []
    if platform.system() == "Windows":
        try:
            cmd = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$s.GetInstalledVoices() | ForEach-Object { "
                "$v = $_.VoiceInfo; Write-Output \"$($v.Name)|$($v.Culture)|$($v.Gender)\" }"
            )
            res = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=8)
            if res.returncode == 0:
                for line in res.stdout.splitlines():
                    parts = [p.strip() for p in line.split("|")]
                    if len(parts) >= 3 and parts[0]:
                        sapi_voices.append({"name": parts[0], "culture": parts[1], "gender": parts[2]})
        except Exception:
            pass

    piper_dir = MODELS_DIR / "piper"
    piper_models = [{"name": p.stem, "path": str(p)} for p in piper_dir.glob("*.onnx")]

    kokoro_dir = MODELS_DIR / "kokoro"
    kokoro_models = [{"name": p.stem, "path": str(p)} for p in kokoro_dir.glob("*.onnx")]

    backends = [
        {
            "id": "sapi5",
            "name": "Windows SAPI5 Local Speech",
            "ready": len(sapi_voices) > 0,
            "offline": True,
            "license": "Windows Built-in",
            "voices": sapi_voices,
        },
        {
            "id": "piper",
            "name": "Piper Neural TTS (ONNX)",
            "ready": len(piper_models) > 0,
            "package_installed": True,
            "offline": True,
            "license": "MIT",
            "models": piper_models,
            "note": "Ready to run offline once a .onnx voice model is placed in models/piper/." if not piper_models else "Ready",
        },
        {
            "id": "kokoro",
            "name": "Kokoro-82M ONNX TTS",
            "ready": len(kokoro_models) > 0 and (kokoro_dir / "voices-v1.0.bin").exists(),
            "package_installed": True,
            "offline": True,
            "license": "Apache-2.0",
            "models": kokoro_models,
            "note": "Place kokoro-v1.0.onnx and voices-v1.0.bin in models/kokoro/ for high-naturalness local speech." if not kokoro_models else "Ready",
        },
    ]
    voicestudio = discover_voicestudio()
    backends.append(
        {
            "id": "voicestudio",
            "name": "VoiceStudio (local API)",
            "ready": voicestudio["ready"],
            "offline": True,
            "license": voicestudio["license"],
            "note": voicestudio["note"],
            "voices": voicestudio["voices"],
        }
    )
    return {
        "backends": backends,
        "sapi_voices": sapi_voices,
        "piper_models": piper_models,
        "kokoro_models": kokoro_models,
        "voicestudio": voicestudio,
    }


def _synthesize_sapi5(text: str, wav_path: Path, voice_name: str = "") -> bool:
    if platform.system() != "Windows":
        return False
    safe_text = text.replace("'", "''")
    safe_voice = voice_name.replace("'", "''")
    out_str = str(wav_path).replace("'", "''")
    select_voice = ""
    if safe_voice:
        select_voice = f"try {{ $synth.SelectVoice('{safe_voice}') }} catch {{}}"
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"{select_voice}; "
        f"$synth.SetOutputToWaveFile('{out_str}'); "
        f"$synth.Speak('{safe_text}'); "
        "$synth.Dispose()"
    )
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=25)
    return res.returncode == 0 and wav_path.exists() and wav_path.stat().st_size > 100


def _synthesize_piper(text: str, wav_path: Path, model_name: str = "") -> bool:
    piper_dir = MODELS_DIR / "piper"
    model_path: Path | None = None
    if model_name:
        candidate = piper_dir / (model_name if model_name.endswith(".onnx") else f"{model_name}.onnx")
        if candidate.exists():
            model_path = candidate
    if model_path is None:
        found = list(piper_dir.glob("*.onnx"))
        if found:
            model_path = found[0]
    if model_path is None:
        return False
    try:
        from piper.voice import PiperVoice

        voice = PiperVoice.load(str(model_path))
        with wave.open(str(wav_path), "wb") as wf:
            voice.synthesize_wav(text, wf)
        return wav_path.exists() and wav_path.stat().st_size > 100
    except Exception:
        return False


def _synthesize_kokoro(text: str, wav_path: Path, voice_name: str = "af_heart") -> bool:
    kokoro_dir = MODELS_DIR / "kokoro"
    model_files = list(kokoro_dir.glob("*.onnx"))
    voices_bin = kokoro_dir / "voices-v1.0.bin"
    if not model_files or not voices_bin.exists():
        return False
    try:
        from kokoro_onnx import Kokoro

        kokoro = Kokoro(str(model_files[0]), str(voices_bin))
        samples, sample_rate = kokoro.create(text, voice=voice_name or "af_heart", speed=1.0, lang="en-us")
        sf.write(str(wav_path), samples, sample_rate)
        return wav_path.exists() and wav_path.stat().st_size > 100
    except Exception:
        return False


def _synthesize_tone_fallback(text: str, wav_path: Path) -> None:
    """Emergency local speech-cadence synth if no OS or ONNX TTS voice is present."""
    sr = 22050
    words = max(1, len(text.split()))
    dur = max(0.8, words * 0.34)
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    envelope = 0.5 * (1 + np.sin(2 * np.pi * (words / dur) * t))
    sig = 0.16 * envelope * np.sin(2 * np.pi * 185 * t)
    sf.write(str(wav_path), sig.astype(np.float32), sr)


def synthesize_speech(
    *,
    text: str,
    output_wav: Path,
    backend: str = "sapi5",
    voice_type: str = "",
    model_name: str = "",
    pitch: float = 1.0,
    speed: float = 1.0,
    emotion: str = "calm",
    language: str = "English",
    pronunciation: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Synthesize local TTS audio with character voice profile and emotion DSP."""
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    processed_text = apply_pronunciation_map(text.strip(), pronunciation)

    # Map 'auto' or generic voice_type to installed Windows voices if sapi5
    chosen_backend = (backend or "sapi5").lower()
    used_backend = chosen_backend
    note = ""

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        raw_wav = Path(tf.name)

    try:
        ok = False
        if chosen_backend == "voicestudio":
            try:
                synthesize_voicestudio(
                    processed_text,
                    raw_wav,
                    voice=voice_type or "default",
                    model=model_name or "tts-1",
                    speed=speed,
                    language=language,
                    emotion=emotion,
                )
                ok = raw_wav.exists() and raw_wav.stat().st_size > 100
            except Exception as exc:
                note = f"VoiceStudio generation failed ({exc.__class__.__name__}); using local fallback."
        elif chosen_backend == "piper":
            ok = _synthesize_piper(processed_text, raw_wav, model_name or voice_type)
            if not ok:
                note = "Piper voice model not found in models/piper/; fell back to Windows SAPI5."
        elif chosen_backend == "kokoro":
            ok = _synthesize_kokoro(processed_text, raw_wav, voice_type or "af_heart")
            if not ok:
                note = "Kokoro ONNX model not found in models/kokoro/; fell back to Windows SAPI5."

        if not ok:
            used_backend = "sapi5"
            tts_text = processed_text
            if language.lower() in ("bangla", "banglish"):
                tts_text = transliterate_bangla_to_phonetic(processed_text)
                if not note:
                    note = "Used phonetic transliteration with Windows SAPI5. Install a Piper bn_BD model for native Bangla neural speech."
            resolved_voice = voice_type
            if not resolved_voice or resolved_voice == "auto":
                resolved_voice = "Microsoft Zira Desktop" if pitch >= 1.05 else "Microsoft David Desktop"
            ok = _synthesize_sapi5(tts_text, raw_wav, resolved_voice)

        if not ok:
            used_backend = "fallback_cadence"
            _synthesize_tone_fallback(processed_text, raw_wav)
            note = "No OS TTS voice responded; generated local timing placeholder audio."

        apply_voice_dsp(raw_wav, output_wav, pitch=pitch, speed=speed, emotion=emotion)
        info = sf.info(str(output_wav))
        duration = round(float(info.duration), 2)
    finally:
        if raw_wav.exists():
            raw_wav.unlink(missing_ok=True)

    return {
        "audio_path": str(output_wav),
        "duration": duration,
        "backend_used": used_backend,
        "note": note,
    }
