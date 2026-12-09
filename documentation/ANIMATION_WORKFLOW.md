# Animation Workflow

MUVORN STUDIO follows a transparent, editable production pipeline:

1. **Script Input** (`Animation Studio -> Script Studio`): Paste or import `.txt` / `.md` scripts. Versions are stored per episode.
2. **Script Analysis**: Extracts scenes, locations, characters, dialogue, narration, actions, inferred emotions, camera suggestions, transitions, and music mood **without altering dialogue**.
3. **User Approval**: Review the structured scene plan and click **Approve Breakdown**.
4. **Scene-by-Scene Generation**:
   - Synthesizes per-character dialogue WAVs using each character's persistent Voice Profile.
   - Generates/loads ambient BGM and mixes tracks via FFmpeg (`loudnorm`).
   - Computes per-frame audio RMS envelopes for accurate mouth lip-sync.
   - Renders animated rigged characters (blinking, breathing, speaking gestures, emotional brows/mouths) against style-matched parallax environments with camera pans & close-ups.
   - Outputs per-scene MP4 + SRT subtitles.
5. **Manual Scene Editing & Regeneration**: Edit any individual scene (dialogue, narration, duration, transition, cast) and regenerate only that scene.
6. **Timeline Editor & Export**: Adjust track volumes, edit subtitles, preview, and export final H.264/AAC MP4.

## Distinguishing Animation Modes

- **2D Rigged Character Animation (Built-in, Ready)**: Animated character limbs, blinking eyes, lip-synced mouths, expressions, and parallax camera cuts.
- **Programmatic Motion Graphics (Built-in, Ready)**: Camera pans/zooms and kinetic titles (clearly labeled as motion graphics, never misrepresented as skeletal animation).
- **ComfyUI / Blender (Optional Connectors)**: Enabled only when locally installed/running and hardware permits.
