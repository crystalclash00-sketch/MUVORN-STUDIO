export interface Project {
  project_id: string;
  series_id?: string | null;
  name: string;
  description: string;
  project_type: string;
  animation_style_id: string;
  orientation: string;
  width: number;
  height: number;
  fps: number;
  default_language: string;
  created_at: string;
  updated_at: string;
  character_count?: number;
  scene_count?: number;
  episode_count?: number;
  episodes?: Episode[];
  series?: SeriesInfo;
}

export interface SeriesInfo {
  series_id: string;
  title: string;
  description: string;
  world_settings: string;
  locations: string[];
  default_style_id: string;
  project_id?: string;
  episode_count?: number;
  character_count?: number;
}

export interface Episode {
  episode_id: string;
  project_id: string;
  episode_number: number;
  title: string;
  synopsis: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface AnimationStyle {
  style_id: string;
  name: string;
  description: string;
  lighting_preferences: string;
  color_palette: string[];
  camera_language: string;
  rendering_preferences: string;
  character_rendering: string;
  environment_rendering: string;
  is_custom: number;
}

export interface VoiceProfile {
  voice_id: string;
  project_id: string;
  character_id: string;
  character_name?: string;
  voice_type: string;
  backend: string;
  model_name: string;
  pitch: number;
  speed: number;
  emotion: string;
  speaking_style: string;
  language: string;
  pronunciation: Record<string, string>;
  sample_audio_path?: string;
}

export interface Character {
  character_id: string;
  project_id: string;
  name: string;
  description: string;
  age_category: string;
  personality: string;
  face_reference: string;
  body_reference: string;
  front_view: string;
  side_view: string;
  back_view: string;
  hair_style: string;
  hair_color: string;
  eye_color: string;
  skin_tone: string;
  outfit_specs: string;
  clothing: string;
  accessories: string;
  height_proportions: string;
  body_proportions: string;
  default_expressions: string;
  speaking_style: string;
  dialogue_preferences: string;
  is_approved: number;
  is_locked: number;
  version: number;
  voice_profile?: VoiceProfile | null;
}

export interface DialogueLine {
  speaker: string;
  text: string;
  emotion?: string;
}

export interface Scene {
  scene_id: string;
  project_id: string;
  episode_id?: string | null;
  scene_number: number;
  title: string;
  location: string;
  environment_description: string;
  background_asset: string;
  characters: string[];
  actions: string;
  dialogue: DialogueLine[];
  narration: string;
  camera_settings: Record<string, any>;
  duration: number;
  animation_settings: Record<string, any>;
  audio_settings: Record<string, any>;
  transition_settings: Record<string, any>;
  status: 'planned' | 'generating' | 'ready' | 'failed';
  preview_video_url?: string | null;
  audio_mix_url?: string | null;
  error_message?: string;
}

export interface ScriptRecord {
  script_id: string;
  project_id: string;
  episode_id?: string | null;
  title: string;
  content: string;
  version: number;
  analysis: {
    scene_count?: number;
    characters_detected?: string[];
    locations_detected?: string[];
    total_estimated_duration?: number;
    scenes?: any[];
  };
  is_approved: number;
  updated_at: string;
}

export interface RenderJob {
  job_id: string;
  project_id: string;
  episode_id?: string | null;
  job_type: string;
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled';
  progress: number;
  message: string;
  output_path: string;
  download_url?: string;
  error_message: string;
  created_at: string;
  updated_at: string;
}

export type NavTab =
  | 'home'
  | 'projects'
  | 'animation'
  | 'characters'
  | 'voices'
  | 'editor'
  | 'assets'
  | 'queue'
  | 'settings'
  | 'github';
