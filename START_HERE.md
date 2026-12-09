# START HERE — MUVORN STUDIO

## 1. Launching the Studio

Run `MUVORN-STUDIO.bat` (or `.\scripts\launch_studio.ps1`).  
The launcher automatically starts the local FastAPI backend on an available port and opens MUVORN STUDIO in a dedicated desktop window (Electron if installed, or Microsoft Edge `--app` window). No manual terminal juggling or port editing is required.

## 2. Create Your First Project

1. On **Home**, click **New Project** (or **Create Series** for multi-episode shows).
2. Enter a name, pick an Animation Style (e.g., *3D Cartoon*, *Anime*, *2D Cartoon*, *Fantasy Animation*), choose **Landscape (16:9)** or **Portrait (9:16)**, FPS, and default language.

## 3. Build & Lock Your Characters

1. Open **Character Studio**.
2. Create your characters (e.g., *Alex* and *Mia*), set their hair/eye/skin colors, outfit, accessories, and personality, or upload custom reference images.
3. Click **Approve & Lock** so MUVORN keeps their appearance consistent across scenes and episodes.

## 4. Assign Voices

1. Open **Voice Studio**.
2. Select each character, pick a local voice, adjust pitch/speed/emotion/language, click **Generate & Audition** to listen, and click **Save Voice Profile to Character**.

## 5. Turn a Script into Animated Scenes & Export

1. Open **Animation Studio** → **Script Studio**.
2. Paste your script (or click **Load Sample Script** / import `.txt` or `.md`).
3. Click **Save Version & Analyze Script**, inspect the scene breakdown, and click **Approve Breakdown**.
4. In **Scene Studio**, click **Generate Scene** (or **Generate All Scenes**) to synthesize dialogue, mix BGM, and render lip-synced character animation.
5. Open **Scene Editor** to adjust track volumes or subtitles, then click **Render & Export Now** to produce your final `.mp4`.
