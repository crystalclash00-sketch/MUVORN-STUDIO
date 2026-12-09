"""SQLite database initialization and helpers for MUVORN STUDIO."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator

from backend.config import DB_PATH

_DB_LOCK = threading.RLock()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str = "") -> str:
    uid = uuid.uuid4().hex[:12]
    return f"{prefix}_{uid}" if prefix else uid


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    with _DB_LOCK:
        conn = get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


DEFAULT_STYLE_PRESETS = [
    {
        "style_id": "style_3d_cartoon",
        "name": "3D Cartoon",
        "description": "Soft stylized 3D shading with expressive silhouettes, warm rim lighting, and crisp depth separation.",
        "lighting_preferences": "Three-point soft studio lighting with warm key and cyan rim highlight",
        "color_palette": ["#1E293B", "#38BDF8", "#FB923C", "#FDE047", "#F8FAFC"],
        "camera_language": "Dynamic eye-level medium shots, smooth push-ins, expressive reaction cuts",
        "rendering_preferences": "Soft specular highlights, ambient occlusion shading, rounded bevels",
        "character_rendering": "Bold stylized eyes, clean cel-to-soft gradient shading, expressive brows",
        "environment_rendering": "Layered depth planes, soft atmospheric haze, stylized architectural silhouettes",
        "is_custom": 0,
    },
    {
        "style_id": "style_anime",
        "name": "Anime",
        "description": "Clean ink linework, dramatic two-tone cel shadows, high-contrast sky gradients, and cinematic framing.",
        "lighting_preferences": "Crisp directional sunlight with dramatic backlight bloom and sky glow",
        "color_palette": ["#0F172A", "#6366F1", "#EC4899", "#38BDF8", "#FEF3C7"],
        "camera_language": "Low-angle hero frames, speed-line emphasis, slow atmospheric pans",
        "rendering_preferences": "Sharp cel shadows, vibrant sky gradients, clean outline strokes",
        "character_rendering": "Detailed anime eyes with specular catchlights, crisp hair highlights",
        "environment_rendering": "Painted sky backdrops, distant parallax silhouettes, floating dust motes",
        "is_custom": 0,
    },
    {
        "style_id": "style_2d_cartoon",
        "name": "2D Cartoon",
        "description": "Bold vector shapes, energetic silhouettes, vibrant flat colors, and readable stage-play blocking.",
        "lighting_preferences": "Bright even stage lighting with subtle drop-shadows",
        "color_palette": ["#18181B", "#22D3EE", "#A855F7", "#FACC15", "#F43F5E"],
        "camera_language": "Clear wide staging, snappy lateral pans, clean two-shots",
        "rendering_preferences": "Thick outer contours, flat high-saturation fills, minimal gradients",
        "character_rendering": "Expressive squash-and-stretch proportions, bold facial features",
        "environment_rendering": "Graphic vector buildings, layered sky clouds, bold foreground framing",
        "is_custom": 0,
    },
    {
        "style_id": "style_roblox",
        "name": "Roblox-inspired",
        "description": "Original blocky modular character proportions, vibrant toy-like shaders, and crisp geometric worlds.",
        "lighting_preferences": "Bright daylight hemisphere with crisp blocky cast shadows",
        "color_palette": ["#0F172A", "#00F0FF", "#EF4444", "#22C55E", "#EAB308"],
        "camera_language": "Third-person adventure framing, playful whip cuts, elevated establishing shots",
        "rendering_preferences": "Glossy plastic bevels, crisp geometric tiles, clean grid horizons",
        "character_rendering": "Blocky modular head/torso/limb silhouettes with crisp painted decals",
        "environment_rendering": "Voxel-inspired platforms, bright skybox, clean geometric props",
        "is_custom": 0,
    },
    {
        "style_id": "style_cinematic_3d",
        "name": "Cinematic 3D",
        "description": "Moody anamorphic framing, volumetric fog bands, realistic light falloff, and grounded proportions.",
        "lighting_preferences": "Low-key moody chiaroscuro with volumetric shafts and subtle rim separation",
        "color_palette": ["#09090B", "#0EA5E9", "#7C3AED", "#F59E0B", "#94A3B8"],
        "camera_language": "Slow dolly pushes, shallow depth cues, over-the-shoulder dialogue framing",
        "rendering_preferences": "Vignetted letterbox contrast, subtle film grain, deep blacks",
        "character_rendering": "Grounded proportions, subtle subsurface skin shading, natural eye reflections",
        "environment_rendering": "Atmospheric depth fog, moody streetlamps or moonlight beams",
        "is_custom": 0,
    },
    {
        "style_id": "style_comic_book",
        "name": "Comic Book",
        "description": "Graphic novel ink hatching, halftone texture accents, bold panel framing, and punchy color contrast.",
        "lighting_preferences": "High-contrast noir ink shadows with vivid accent color washes",
        "color_palette": ["#09090B", "#F43F5E", "#FBBF24", "#06B6D4", "#F8FAFC"],
        "camera_language": "Dutch angles for tension, dramatic close-ups, graphic panel transitions",
        "rendering_preferences": "Heavy black ink outlines, subtle halftone dot overlays, punchy contrast",
        "character_rendering": "Bold ink contour lines, graphic shadow blocks, intense expressions",
        "environment_rendering": "Architectural ink crosshatching, stylized sky washes",
        "is_custom": 0,
    },
    {
        "style_id": "style_fantasy",
        "name": "Fantasy Animation",
        "description": "Painterly enchanted atmosphere, luminous arcane particles, rich jewel tones, and storybook grandeur.",
        "lighting_preferences": "Ethereal golden-hour glow mixed with arcane cyan and violet rim light",
        "color_palette": ["#1E1B4B", "#9D4EDD", "#00F0FF", "#F59E0B", "#34D399"],
        "camera_language": "Sweeping crane reveals, mystical slow zooms, atmospheric wide vistas",
        "rendering_preferences": "Soft bloom particles, painterly sky gradients, glowing runes",
        "character_rendering": "Flowing cloaks/hair accents, luminous eyes, detailed fantasy silhouettes",
        "environment_rendering": "Ancient spires, floating embers, misty forest or enchanted town square",
        "is_custom": 0,
    },
    {
        "style_id": "style_realistic_stylized",
        "name": "Realistic Stylized Animation",
        "description": "Balanced semi-realistic anatomy with rich painted textures, natural color grading, and nuanced acting.",
        "lighting_preferences": "Naturalistic bounced daylight or warm interior practical lighting",
        "color_palette": ["#111827", "#3B82F6", "#D97706", "#10B981", "#E5E7EB"],
        "camera_language": "Naturalistic documentary-inspired framing, steady tripod & subtle handheld feel",
        "rendering_preferences": "Subtle texture grain, natural tonal curve, restrained bloom",
        "character_rendering": "Naturalistic facial proportions, subtle micro-expressions, tailored outfits",
        "environment_rendering": "Grounded natural landscapes, balanced atmospheric perspective",
        "is_custom": 0,
    },
]


def init_db() -> None:
    """Create all tables and seed default animation style presets."""
    with db_session() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS series (
                series_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                world_settings TEXT DEFAULT '',
                locations_json TEXT DEFAULT '[]',
                default_style_id TEXT DEFAULT 'style_3d_cartoon',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS projects (
                project_id TEXT PRIMARY KEY,
                series_id TEXT REFERENCES series(series_id) ON DELETE SET NULL,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                project_type TEXT NOT NULL DEFAULT 'Short Animation',
                animation_style_id TEXT NOT NULL DEFAULT 'style_3d_cartoon',
                orientation TEXT NOT NULL DEFAULT 'LANDSCAPE',
                width INTEGER NOT NULL DEFAULT 1920,
                height INTEGER NOT NULL DEFAULT 1080,
                fps INTEGER NOT NULL DEFAULT 24,
                default_language TEXT NOT NULL DEFAULT 'English',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS animation_styles (
                style_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                reference_images_json TEXT DEFAULT '[]',
                lighting_preferences TEXT DEFAULT '',
                color_palette_json TEXT DEFAULT '[]',
                camera_language TEXT DEFAULT '',
                rendering_preferences TEXT DEFAULT '',
                character_rendering TEXT DEFAULT '',
                environment_rendering TEXT DEFAULT '',
                is_custom INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS episodes (
                episode_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
                episode_number INTEGER NOT NULL DEFAULT 1,
                title TEXT NOT NULL,
                synopsis TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'draft',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS characters (
                character_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                age_category TEXT DEFAULT 'Young Adult',
                personality TEXT DEFAULT '',
                face_reference TEXT DEFAULT '',
                body_reference TEXT DEFAULT '',
                front_view TEXT DEFAULT '',
                side_view TEXT DEFAULT '',
                back_view TEXT DEFAULT '',
                hair_style TEXT DEFAULT 'Medium tousled',
                hair_color TEXT DEFAULT '#2A1F1D',
                eye_color TEXT DEFAULT '#38BDF8',
                skin_tone TEXT DEFAULT '#F1C7A8',
                outfit_specs TEXT DEFAULT '',
                clothing TEXT DEFAULT 'Jacket and trousers',
                accessories TEXT DEFAULT '',
                height_proportions TEXT DEFAULT '1.0',
                body_proportions TEXT DEFAULT 'Balanced',
                default_expressions TEXT DEFAULT 'neutral, happy, surprised, determined',
                speaking_style TEXT DEFAULT 'Natural conversational',
                dialogue_preferences TEXT DEFAULT '',
                character_settings_json TEXT DEFAULT '{}',
                is_approved INTEGER NOT NULL DEFAULT 0,
                is_locked INTEGER NOT NULL DEFAULT 1,
                version INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS character_versions (
                version_id TEXT PRIMARY KEY,
                character_id TEXT NOT NULL REFERENCES characters(character_id) ON DELETE CASCADE,
                project_id TEXT NOT NULL,
                version_number INTEGER NOT NULL,
                change_note TEXT DEFAULT '',
                snapshot_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS voice_profiles (
                voice_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
                character_id TEXT UNIQUE REFERENCES characters(character_id) ON DELETE CASCADE,
                voice_type TEXT NOT NULL DEFAULT 'auto',
                backend TEXT NOT NULL DEFAULT 'sapi5',
                model_name TEXT DEFAULT '',
                pitch REAL NOT NULL DEFAULT 1.0,
                speed REAL NOT NULL DEFAULT 1.0,
                emotion TEXT NOT NULL DEFAULT 'calm',
                speaking_style TEXT DEFAULT 'Natural',
                language TEXT NOT NULL DEFAULT 'English',
                pronunciation_json TEXT DEFAULT '{}',
                sample_audio_path TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS scripts (
                script_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
                episode_id TEXT REFERENCES episodes(episode_id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                version INTEGER NOT NULL DEFAULT 1,
                analysis_json TEXT DEFAULT '{}',
                is_approved INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS scenes (
                scene_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
                episode_id TEXT REFERENCES episodes(episode_id) ON DELETE CASCADE,
                script_id TEXT REFERENCES scripts(script_id) ON DELETE SET NULL,
                scene_number INTEGER NOT NULL,
                title TEXT NOT NULL,
                location TEXT DEFAULT '',
                environment_description TEXT DEFAULT '',
                background_asset TEXT DEFAULT '',
                characters_json TEXT DEFAULT '[]',
                actions TEXT DEFAULT '',
                dialogue_json TEXT DEFAULT '[]',
                narration TEXT DEFAULT '',
                camera_settings_json TEXT DEFAULT '{}',
                duration REAL NOT NULL DEFAULT 5.0,
                animation_settings_json TEXT DEFAULT '{}',
                audio_settings_json TEXT DEFAULT '{}',
                transition_settings_json TEXT DEFAULT '{}',
                status TEXT NOT NULL DEFAULT 'planned',
                preview_video_path TEXT DEFAULT '',
                audio_mix_path TEXT DEFAULT '',
                subtitle_path TEXT DEFAULT '',
                error_message TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS timeline_tracks (
                track_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
                episode_id TEXT REFERENCES episodes(episode_id) ON DELETE CASCADE,
                track_type TEXT NOT NULL,
                label TEXT NOT NULL,
                clips_json TEXT NOT NULL DEFAULT '[]',
                volume REAL NOT NULL DEFAULT 1.0,
                muted INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS assets (
                asset_id TEXT PRIMARY KEY,
                project_id TEXT REFERENCES projects(project_id) ON DELETE CASCADE,
                asset_type TEXT NOT NULL,
                name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                metadata_json TEXT DEFAULT '{}',
                is_shared INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS render_jobs (
                job_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
                episode_id TEXT,
                job_type TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued',
                progress REAL NOT NULL DEFAULT 0.0,
                message TEXT DEFAULT '',
                params_json TEXT DEFAULT '{}',
                output_path TEXT DEFAULT '',
                error_message TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )

        now = utc_now()
        for preset in DEFAULT_STYLE_PRESETS:
            conn.execute(
                """
                INSERT OR IGNORE INTO animation_styles (
                    style_id, name, description, reference_images_json,
                    lighting_preferences, color_palette_json, camera_language,
                    rendering_preferences, character_rendering, environment_rendering,
                    is_custom, created_at
                ) VALUES (?, ?, ?, '[]', ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    preset["style_id"],
                    preset["name"],
                    preset["description"],
                    preset["lighting_preferences"],
                    json.dumps(preset["color_palette"]),
                    preset["camera_language"],
                    preset["rendering_preferences"],
                    preset["character_rendering"],
                    preset["environment_rendering"],
                    preset["is_custom"],
                    now,
                ),
            )
