# VoiceStudio Local TTS Integration

MUVORN can optionally use a separately installed VoiceStudio instance as a local speech provider. VoiceStudio is not copied into this repository and its model weights are not bundled.

## Setup

1. Install and launch VoiceStudio on the same Windows PC as MUVORN.
2. Confirm its local API is available at `http://127.0.0.1:3900`.
3. In MUVORN Voice Studio, refresh the page and select **VoiceStudio (local API)**.
4. Select a voice profile returned by VoiceStudio. Use `tts-1` as the engine/model value unless you have a specific installed engine ID.
5. Keep VoiceStudio running while generating audio. MUVORN passes Bangla as `bn`, English as `en`, and leaves Banglish on automatic language detection.

The default connection is `http://127.0.0.1:3900`. To use another local/private endpoint, set `MUVORN_VOICESTUDIO_URL` in the environment that launches the MUVORN backend. If VoiceStudio has an API key configured, also set `MUVORN_VOICESTUDIO_API_KEY` there. Do not put the key in frontend code or commit it to Git.

Example PowerShell session:

```powershell
$env:MUVORN_VOICESTUDIO_URL = "http://127.0.0.1:3900"
# Only if your VoiceStudio server requires a key:
# $env:MUVORN_VOICESTUDIO_API_KEY = "your-local-api-key"
.\scripts\launch_studio.ps1
```

## Important limits

- This is a local bridge, not a hosted speech service. A Vercel-hosted frontend cannot reach `127.0.0.1` on your PC from Vercel's server. The MUVORN backend and VoiceStudio need to run on the same machine, or on a private network endpoint configured by the user.
- Model availability, language support, speed, RAM requirements, and output quality depend on the exact VoiceStudio engine and model installed. Verify Bangla and Banglish with sample dialogue before using a model for a full episode.
- VoiceStudio app source is AGPL-3.0. Its model weights, tokenizers, voices, and third-party assets have separate licences. Review the exact model's terms before using it. The default OmniVoice weights are identified by upstream as CC-BY-NC; do not assume they are suitable for commercial use.
- Do not commit downloaded model weights, voice samples, API keys, or private voice recordings to this repository.
- Existing SAPI5, Piper, and Kokoro backends remain available as fallbacks.
