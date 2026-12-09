"""Optional helper to download free Piper ONNX / Kokoro voice models outside Git."""

from __future__ import annotations

import argparse
from pathlib import Path
import requests

from backend.config import MODELS_DIR

PIPER_VOICES = {
    "en_US-lessac-medium": (
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json",
    ),
    "en_US-ryan-medium": (
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/medium/en_US-ryan-medium.onnx",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/medium/en_US-ryan-medium.onnx.json",
    ),
}


def download_file(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url} -> {dest}")
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with dest.open("wb") as f:
            for chunk in r.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)


def main() -> None:
    parser = argparse.ArgumentParser(description="Download optional local TTS models for MUVORN STUDIO")
    parser.add_argument("--piper", choices=list(PIPER_VOICES.keys()), help="Piper ONNX voice to download")
    args = parser.parse_args()
    if args.piper:
        onnx_url, json_url = PIPER_VOICES[args.piper]
        download_file(onnx_url, MODELS_DIR / "piper" / f"{args.piper}.onnx")
        download_file(json_url, MODELS_DIR / "piper" / f"{args.piper}.onnx.json")
        print("Done.")
    else:
        print("Available Piper voices:", ", ".join(PIPER_VOICES.keys()))


if __name__ == "__main__":
    main()
