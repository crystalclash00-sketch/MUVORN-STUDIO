import React, { useState } from 'react';
import { Film, Monitor, Smartphone, Square, Sparkles, X } from 'lucide-react';
import { AnimationStyle } from '../types/studio';
import { api } from '../api/client';

interface Props {
  styles: AnimationStyle[];
  mode: 'project' | 'series';
  onClose: () => void;
  onCreated: (projectId: string) => void;
}

const PROJECT_TYPES = [
  'Animated Series',
  'Standalone Animated Movie',
  'Short Animation',
  'Storytelling Video',
  'Experimental Animation',
];

const ORIENTATION_PRESETS = [
  { id: 'LANDSCAPE', label: 'Landscape 16:9', w: 1920, h: 1080, icon: Monitor },
  { id: 'PORTRAIT', label: 'Portrait 9:16', w: 1080, h: 1920, icon: Smartphone },
  { id: 'SQUARE', label: 'Square 1:1', w: 1080, h: 1080, icon: Square },
  { id: 'CUSTOM', label: 'Custom Dimensions', w: 1280, h: 720, icon: Film },
];

export const NewProjectModal: React.FC<Props> = ({ styles, mode, onClose, onCreated }) => {
  const [name, setName] = useState(mode === 'series' ? 'The Mystery Town' : '');
  const [description, setDescription] = useState('');
  const [worldSettings, setWorldSettings] = useState('');
  const [projectType, setProjectType] = useState(mode === 'series' ? 'Animated Series' : 'Short Animation');
  const [styleId, setStyleId] = useState(styles[0]?.style_id || 'style_3d_cartoon');
  const [orientation, setOrientation] = useState('LANDSCAPE');
  const [width, setWidth] = useState(1920);
  const [height, setHeight] = useState(1080);
  const [fps, setFps] = useState(24);
  const [language, setLanguage] = useState('English');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const selectOrientation = (presetId: string, w: number, h: number) => {
    setOrientation(presetId);
    if (presetId !== 'CUSTOM') {
      setWidth(w);
      setHeight(h);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setError('Please enter a name.');
      return;
    }
    setSaving(true);
    setError('');
    try {
      if (mode === 'series') {
        const res = await api.createSeries({
          title: name.trim(),
          description,
          world_settings: worldSettings,
          locations: ['Town Square', 'Secret Basement'],
          default_style_id: styleId,
          orientation,
          width,
          height,
          fps,
          default_language: language,
        });
        onCreated(res.project.project_id);
      } else {
        const res = await api.createProject({
          name: name.trim(),
          description,
          project_type: projectType,
          animation_style_id: styleId,
          orientation,
          width,
          height,
          fps,
          default_language: language,
        });
        onCreated(res.project_id);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to create');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
      <div className="studio-panel w-full max-w-2xl rounded-2xl p-6 shadow-2xl border border-white/10 max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between mb-5">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-[#00F0FF]/10 text-[#00F0FF]">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-white">
                {mode === 'series' ? 'Create New Animated Series' : 'Create New Animation Project'}
              </h2>
              <p className="text-xs text-zinc-400">
                Isolated character library, assets, and settings per project.
              </p>
            </div>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg text-zinc-400 hover:text-white hover:bg-white/5">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-zinc-400 mb-1">
                {mode === 'series' ? 'Series Title' : 'Project Name'}
              </label>
              <input
                className="studio-input w-full"
                placeholder="e.g., Lanterns of Eldoria"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>

            {mode === 'project' ? (
              <div>
                <label className="block text-xs font-medium text-zinc-400 mb-1">Project Type</label>
                <select className="studio-input w-full" value={projectType} onChange={(e) => setProjectType(e.target.value)}>
                  {PROJECT_TYPES.map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
              </div>
            ) : (
              <div>
                <label className="block text-xs font-medium text-zinc-400 mb-1">Default Language</label>
                <select className="studio-input w-full" value={language} onChange={(e) => setLanguage(e.target.value)}>
                  <option value="English">English</option>
                  <option value="Bangla">Bangla</option>
                  <option value="Banglish">Banglish</option>
                </select>
              </div>
            )}
          </div>

          <div>
            <label className="block text-xs font-medium text-zinc-400 mb-1">Description</label>
            <textarea
              className="studio-input w-full h-16 resize-none"
              placeholder="Brief premise, tone, or production notes..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>

          {mode === 'series' && (
            <div>
              <label className="block text-xs font-medium text-zinc-400 mb-1">World & Continuity Settings</label>
              <textarea
                className="studio-input w-full h-16 resize-none"
                placeholder="Shared world lore, recurring locations, visual rules across episodes..."
                value={worldSettings}
                onChange={(e) => setWorldSettings(e.target.value)}
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-zinc-400 mb-2">Animation Style Preset</label>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {styles.map((s) => (
                <button
                  type="button"
                  key={s.style_id}
                  onClick={() => setStyleId(s.style_id)}
                  className={`p-2.5 rounded-xl border text-left transition ${
                    styleId === s.style_id
                      ? 'border-[#00F0FF] bg-[#00F0FF]/10 text-white shadow-cyan-glow'
                      : 'border-white/10 bg-[#111115] text-zinc-300 hover:border-white/25'
                  }`}
                >
                  <div className="text-xs font-semibold truncate">{s.name}</div>
                  <div className="flex gap-1 mt-1.5">
                    {(s.color_palette || []).slice(0, 4).map((hex, i) => (
                      <span key={i} className="w-3 h-3 rounded-full border border-white/20" style={{ backgroundColor: hex }} />
                    ))}
                  </div>
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-zinc-400 mb-2">Video Orientation & Dimensions</label>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {ORIENTATION_PRESETS.map((o) => {
                const Icon = o.icon;
                return (
                  <button
                    type="button"
                    key={o.id}
                    onClick={() => selectOrientation(o.id, o.w, o.h)}
                    className={`p-2.5 rounded-xl border flex flex-col items-start gap-1 transition ${
                      orientation === o.id
                        ? 'border-[#9D4EDD] bg-[#9D4EDD]/15 text-white'
                        : 'border-white/10 bg-[#111115] text-zinc-400 hover:text-white'
                    }`}
                  >
                    <Icon className="w-4 h-4 text-[#00F0FF]" />
                    <span className="text-xs font-medium">{o.label}</span>
                    {o.id !== 'CUSTOM' && <span className="text-[10px] text-zinc-500">{o.w}×{o.h}</span>}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Width (px)</label>
              <input
                type="number"
                className="studio-input w-full"
                value={width}
                onChange={(e) => {
                  setOrientation('CUSTOM');
                  setWidth(Number(e.target.value));
                }}
              />
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Height (px)</label>
              <input
                type="number"
                className="studio-input w-full"
                value={height}
                onChange={(e) => {
                  setOrientation('CUSTOM');
                  setHeight(Number(e.target.value));
                }}
              />
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Frame Rate</label>
              <select className="studio-input w-full" value={fps} onChange={(e) => setFps(Number(e.target.value))}>
                <option value={24}>24 FPS (Cinema)</option>
                <option value={25}>25 FPS (PAL)</option>
                <option value={30}>30 FPS (Standard)</option>
                <option value={60}>60 FPS (Smooth)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Language</label>
              <select className="studio-input w-full" value={language} onChange={(e) => setLanguage(e.target.value)}>
                <option value="English">English</option>
                <option value="Bangla">Bangla</option>
                <option value="Banglish">Banglish</option>
              </select>
            </div>
          </div>

          {error && <div className="p-3 rounded-lg bg-rose-500/15 border border-rose-500/40 text-xs text-rose-300">{error}</div>}

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="px-4 py-2 rounded-lg text-sm text-zinc-300 hover:bg-white/5">
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-5 py-2 rounded-lg text-sm font-semibold bg-gradient-to-r from-[#00F0FF] to-[#9D4EDD] text-black hover:opacity-90 disabled:opacity-50"
            >
              {saving ? 'Creating...' : mode === 'series' ? 'Create Series' : 'Create Project'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
