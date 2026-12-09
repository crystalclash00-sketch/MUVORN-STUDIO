# Character Consistency Guide

## How MUVORN STUDIO Enforces Consistency

1. **Persistent Character Bible**: Stores Character ID, name, age, personality, hair style/color, eye color, skin tone, outfit specifications, accessories, height/body proportions, expressions, speaking style, and reference image paths (`face_reference`, `body_reference`, `front_view`, `side_view`, `back_view`).
2. **Approval & Locking**: Clicking **Approve & Lock** sets `is_approved = 1` and `is_locked = 1`. Subsequent edits to appearance fields return `409 Conflict` unless the user explicitly approves a new version with a change note.
3. **Version History**: Every intentional Character Bible or reference update creates an immutable snapshot in `character_versions`.
4. **Deterministic Visual Rendering**: The built-in 2D Character Rig reads exact hex colors, proportions, clothing, accessories, or uploaded custom sprite images directly from the locked Character Bible—eliminating random face/outfit drift across scenes and episodes.
5. **Project Isolation**: Unrelated projects never share characters. Only episodes within the same Project or Series share approved Character Bibles.

## Honest Limitation Note

If connecting external diffusion models (e.g., optional ComfyUI IP-Adapter), text prompts alone cannot guarantee 100% pixel-identical character faces; always attach approved Front/Face reference images and verify outputs manually before final export.
