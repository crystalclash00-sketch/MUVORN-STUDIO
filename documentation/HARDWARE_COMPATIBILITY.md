# Hardware Compatibility Report

## Inspected Target System

- **CPU**: AMD Ryzen 5 5600G with Radeon Graphics (6 physical cores / 12 logical threads)
- **System RAM**: ~7.3 GB usable (8 GB physical, ~0.7 GB reserved for integrated GPU)
- **GPU**: AMD Radeon(TM) Graphics (Vega 7 integrated GPU, ~512 MB dedicated VRAM reported, driver `31.0.21925.1001`)
- **Storage**: `C:` (~58 GB free), `D:` (~104 GB free)
- **Acceleration Policy**:
  - **NVIDIA CUDA**: Never installed or enabled.
  - **ROCm on Windows**: Not supported on Ryzen 5600G Vega iGPU; never forced.
  - **CPU + FFmpeg + ONNX Runtime**: Primary, verified, reliable execution path.
  - **DirectML (`onnxruntime-directml`)**: Optional if needed for lightweight ONNX models; not required for core studio operation.

## Model & Engine Guidance

| Capability | Status on Ryzen 5 5600G (7.3 GB RAM / 512 MB iGPU) |
|---|---|
| 2D Rigged Character Animation + Lip-Sync | **Supported & Fast** |
| Local TTS (SAPI5 + Librosa Emotion DSP / Piper ONNX) | **Supported & Fast** |
| FFmpeg Multi-Track Audio Mixing & MP4 Export (720p/1080p) | **Supported & Fast** |
| 4K FFmpeg Export | Supported (slower CPU encode) |
| Stable Diffusion 1.5 / SDXL / AnimateDiff / SVD | **Not Recommended / Disabled by Guard** (requires 8–16 GB dedicated VRAM & 16–32 GB RAM) |
