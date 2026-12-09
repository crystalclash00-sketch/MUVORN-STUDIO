"""Hardware and local software capability inspection for MUVORN STUDIO."""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Any

from backend.config import FFMPEG_BIN, FFPROBE_BIN, MODELS_DIR, ROOT_DIR


def _run_powershell_json(script: str) -> Any:
    if platform.system() != "Windows":
        return None
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", f"{script} | ConvertTo-Json -Depth 3"],
            capture_output=True,
            text=True,
            timeout=8,
        )
        if res.returncode == 0 and res.stdout.strip():
            return json.loads(res.stdout)
    except Exception:
        pass
    return None


def _check_python_module(name: str, dist_name: str | None = None) -> dict[str, Any]:
    import importlib.metadata
    import importlib.util

    pkg_candidates = [dist_name or name, name.replace("_", "-")]
    for dist in pkg_candidates:
        try:
            ver = importlib.metadata.version(dist)
            return {"installed": True, "version": str(ver)}
        except importlib.metadata.PackageNotFoundError:
            pass
    spec = importlib.util.find_spec(name)
    return {"installed": bool(spec), "version": "installed" if spec else None}


def detect_hardware_profile() -> dict[str, Any]:
    """Inspect CPU, RAM, storage, GPU (with AMD focus), drivers, and acceleration."""
    cpu_name = platform.processor() or "Unknown CPU"
    cores_logical = os.cpu_count() or 1
    cores_physical = cores_logical
    ram_total_gb = 0.0
    ram_available_gb = 0.0
    gpus: list[dict[str, Any]] = []

    if platform.system() == "Windows":
        cpu_info = _run_powershell_json(
            "Get-CimInstance Win32_Processor | Select-Object -First 1 Name,NumberOfCores,NumberOfLogicalProcessors"
        )
        if isinstance(cpu_info, dict):
            cpu_name = cpu_info.get("Name") or cpu_name
            cores_physical = int(cpu_info.get("NumberOfCores") or cores_physical)
            cores_logical = int(cpu_info.get("NumberOfLogicalProcessors") or cores_logical)

        mem_info = _run_powershell_json(
            "Get-CimInstance Win32_OperatingSystem | Select-Object TotalVisibleMemorySize,FreePhysicalMemory"
        )
        if isinstance(mem_info, dict):
            ram_total_gb = round((mem_info.get("TotalVisibleMemorySize", 0) or 0) / (1024 * 1024), 2)
            ram_available_gb = round((mem_info.get("FreePhysicalMemory", 0) or 0) / (1024 * 1024), 2)

        gpu_raw = _run_powershell_json(
            "Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,DriverVersion,VideoProcessor,Status"
        )
        if isinstance(gpu_raw, dict):
            gpu_raw = [gpu_raw]
        if isinstance(gpu_raw, list):
            for g in gpu_raw:
                name = str(g.get("Name") or "Unknown GPU")
                adapter_bytes = int(g.get("AdapterRAM") or 0)
                vram_mb = round(adapter_bytes / (1024 * 1024), 1)
                vendor = "AMD" if ("AMD" in name.upper() or "RADEON" in name.upper()) else (
                    "NVIDIA" if "NVIDIA" in name.upper() else ("Intel" if "INTEL" in name.upper() else "Other")
                )
                gpus.append({
                    "name": name,
                    "vendor": vendor,
                    "vram_mb": vram_mb,
                    "driver_version": g.get("DriverVersion"),
                    "processor": g.get("VideoProcessor"),
                    "status": g.get("Status"),
                })

    disk_usage = shutil.disk_usage(ROOT_DIR)
    storage_free_gb = round(disk_usage.free / (1024 ** 3), 2)
    storage_total_gb = round(disk_usage.total / (1024 ** 3), 2)

    amd_gpus = [g for g in gpus if g["vendor"] == "AMD"]
    has_amd = len(amd_gpus) > 0
    max_vram_mb = max((g["vram_mb"] for g in gpus), default=0.0)
    is_integrated_amd = has_amd and (
        max_vram_mb <= 2048 or any("RADEON(TM) GRAPHICS" in g["name"].upper() for g in amd_gpus)
    )

    # Check ONNX Runtime providers
    ort_providers: list[str] = []
    try:
        import onnxruntime as ort
        ort_providers = list(ort.get_available_providers())
    except Exception:
        pass

    has_directml = "DmlExecutionProvider" in ort_providers
    has_cuda = False  # Explicitly never enable/install CUDA on AMD systems

    # External optional tools check
    blender_bin = shutil.which("blender")
    comfyui_url = os.environ.get("MUVORN_COMFYUI_URL", "http://127.0.0.1:8188")
    comfyui_reachable = False
    try:
        import requests
        r = requests.get(f"{comfyui_url}/system_stats", timeout=0.7)
        comfyui_reachable = r.status_code == 200
    except Exception:
        comfyui_reachable = False

    # Model files present locally
    piper_models = [p.name for p in (MODELS_DIR / "piper").glob("*.onnx")]
    kokoro_models = [p.name for p in (MODELS_DIR / "kokoro").glob("*.onnx")]
    whisper_local_dir = Path(r"D:\models\whisper.cpp")
    whisper_models = [p.name for p in (MODELS_DIR / "whisper").glob("*")]
    if whisper_local_dir.exists():
        whisper_models.extend([p.name for p in whisper_local_dir.glob("*") if not p.name.startswith(".")])

    # Determine recommended runtime profile
    warnings: list[str] = []
    if ram_total_gb and ram_total_gb < 12:
        warnings.append(
            f"System has {ram_total_gb} GB usable RAM. Heavy diffusion video models (AnimateDiff / SVD / SDXL) "
            "are not recommended and will likely exceed memory. MUVORN STUDIO defaults to CPU-optimized 2D character rig animation + FFmpeg compositing."
        )
    if is_integrated_amd:
        warnings.append(
            "Detected integrated AMD Radeon graphics (~512 MB dedicated VRAM). ROCm and CUDA are not applicable; "
            "CPU fallback and optional DirectML/ONNX acceleration are supported."
        )
    if not FFMPEG_BIN:
        warnings.append("FFmpeg executable was not found. Video rendering and audio mixing require FFmpeg.")

    recommended_mode = "cpu_2d_rig_and_ffmpeg"
    if comfyui_reachable and not is_integrated_amd and max_vram_mb >= 6144:
        recommended_mode = "comfyui_hybrid"

    return {
        "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "cpu": {
            "name": cpu_name.strip(),
            "physical_cores": cores_physical,
            "logical_cores": cores_logical,
        },
        "memory": {
            "total_gb": ram_total_gb,
            "available_gb": ram_available_gb,
        },
        "storage": {
            "drive": str(ROOT_DIR.drive or ROOT_DIR),
            "free_gb": storage_free_gb,
            "total_gb": storage_total_gb,
        },
        "gpus": gpus,
        "amd_detected": has_amd,
        "integrated_amd_igpu": is_integrated_amd,
        "acceleration": {
            "cuda": has_cuda,
            "rocm_windows_supported": False,
            "directml_available": has_directml,
            "onnx_providers": ort_providers,
            "cpu_fallback": True,
            "recommended_profile": recommended_mode,
        },
        "tools": {
            "ffmpeg": {"installed": bool(FFMPEG_BIN), "path": FFMPEG_BIN},
            "ffprobe": {"installed": bool(FFPROBE_BIN), "path": FFPROBE_BIN},
            "blender": {"installed": bool(blender_bin), "path": blender_bin},
            "comfyui": {"reachable": comfyui_reachable, "url": comfyui_url},
            "piper_tts": _check_python_module("piper", "piper-tts"),
            "kokoro_onnx": _check_python_module("kokoro_onnx", "kokoro-onnx"),
            "faster_whisper": _check_python_module("faster_whisper", "faster-whisper"),
            "librosa": _check_python_module("librosa"),
            "opencv": _check_python_module("cv2", "opencv-python"),
            "windows_sapi5": {"installed": platform.system() == "Windows"},
        },
        "local_models": {
            "piper": piper_models,
            "kokoro": kokoro_models,
            "whisper": whisper_models,
        },
        "warnings": warnings,
    }
