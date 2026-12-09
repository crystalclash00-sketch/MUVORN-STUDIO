"""Real local audio DSP for character pitch, speed, and emotional delivery."""

from __future__ import annotations

from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, lfilter

EMOTION_PRESETS = {
    "calm": {"pitch_semitones": 0.0, "rate": 0.96, "gain": 1.0, "lowpass": None, "echo": False},
    "happy": {"pitch_semitones": 1.2, "rate": 1.06, "gain": 1.08, "lowpass": None, "echo": False},
    "excited": {"pitch_semitones": 1.8, "rate": 1.14, "gain": 1.12, "lowpass": None, "echo": False},
    "sad": {"pitch_semitones": -1.4, "rate": 0.88, "gain": 0.92, "lowpass": 5200.0, "echo": False},
    "serious": {"pitch_semitones": -1.0, "rate": 0.95, "gain": 1.05, "lowpass": None, "echo": False},
    "angry": {"pitch_semitones": -0.5, "rate": 1.08, "gain": 1.18, "lowpass": None, "echo": False},
    "mysterious": {"pitch_semitones": -0.8, "rate": 0.91, "gain": 0.98, "lowpass": 4800.0, "echo": True},
    "surprised": {"pitch_semitones": 2.0, "rate": 1.08, "gain": 1.1, "lowpass": None, "echo": False},
    "determined": {"pitch_semitones": -0.4, "rate": 1.02, "gain": 1.08, "lowpass": None, "echo": False},
    "narration": {"pitch_semitones": -0.6, "rate": 0.97, "gain": 1.05, "lowpass": None, "echo": False},
}


def apply_voice_dsp(
    input_wav: Path,
    output_wav: Path,
    *,
    pitch: float = 1.0,
    speed: float = 1.0,
    emotion: str = "calm",
) -> Path:
    """Apply pitch shifting, speed scaling, and emotional filtering to a WAV file."""
    y, sr = sf.read(str(input_wav), dtype="float32")
    if y.ndim > 1:
        y = np.mean(y, axis=1)

    if len(y) == 0:
        sf.write(str(output_wav), np.zeros(int(sr * 0.5), dtype=np.float32), sr)
        return output_wav

    preset = EMOTION_PRESETS.get((emotion or "calm").lower(), EMOTION_PRESETS["calm"])
    # Convert multiplicative pitch (0.7..1.4) to semitones + emotion offset
    pitch_clamped = max(0.65, min(1.5, float(pitch)))
    semitones = float(12.0 * np.log2(pitch_clamped)) + preset["pitch_semitones"]
    if abs(semitones) > 0.15 and len(y) > 2048:
        y = librosa.effects.pitch_shift(y, sr=sr, n_steps=semitones)

    effective_rate = max(0.65, min(1.5, float(speed) * preset["rate"]))
    if abs(effective_rate - 1.0) > 0.03 and len(y) > 2048:
        y = librosa.effects.time_stretch(y, rate=effective_rate)

    if preset["lowpass"] and sr > preset["lowpass"] * 2.2:
        b, a = butter(3, preset["lowpass"] / (0.5 * sr), btype="low")
        y = lfilter(b, a, y).astype(np.float32)

    if emotion.lower() == "angry":
        # Gentle soft saturation for intensity
        y = np.tanh(y * 1.45).astype(np.float32)

    if preset["echo"]:
        delay = int(sr * 0.09)
        if len(y) > delay:
            echo = np.zeros_like(y)
            echo[delay:] = y[:-delay] * 0.22
            y = y + echo

    y = y * preset["gain"]
    peak = float(np.max(np.abs(y))) if len(y) else 1.0
    if peak > 0.92:
        y = y * (0.92 / peak)

    output_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(output_wav), y.astype(np.float32), sr)
    return output_wav
