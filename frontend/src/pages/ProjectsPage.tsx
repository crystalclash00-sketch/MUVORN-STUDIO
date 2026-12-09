import React, { useState } from 'react';
import { Archive, Check, Film, Layers, Plus, ShieldCheck, Trash2 } from 'lucide-react';
import { AnimationStyle, Episode, Project, SeriesInfo } from '../types/studio';
import { api } from '../api/client';

interface Props {
  projects: Project[];
  seriesList: SeriesInfo[];
  styles: AnimationStyle[];
  activeProject: Project | null;
  activeEpisodeId: string | null;
  onSelectProject: (id: string) => void;
  onSelectEpisode: (epId: string) => void;
  onRefresh: () => Promise<void>;
  onOpenNewProject: () => void;
  onOpenNewSeries: () => void;
}

export const ProjectsPage: React.FC<Props> = ({
  projects,
  seriesList,
  styles,
  activeProject,
  activeEpisodeId,
  onSelectProject,
  onSelectEpisode,
  onRefresh,
  onOpenNewProject,
  onOpenNewSeries,
}) => {
  const [newEpTitle, setNewEpTitle] = useState('');
  const [newEpSynopsis, setNewEpSynopsis] = useState('');
  const [statusMsg, setStatusMsg] = useState('');
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);

  const handleAddEpisode = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProject || !newEpTitle.trim()) return;
    const ep: Episode = await api.createEpisode(activeProject.project_id, {
      title: newEpTitle.trim(),
      synopsis: newEpSynopsis.trim(),
    });
    setNewEpTitle('');
    setNewEpSynopsis('');
    await onRefresh();
    onSelectEpisode(ep.episode_id);
    setStatusMsg(`Added Episode ${ep.episode_number}: ${ep.title}. Shared Character Bible & Voices preserved.`);
  };

  const handleBackup = async (projectId: string) => {
    const res = await api.backupProject(projectId);
    setStatusMsg(`Backup created: ${res.filename}`);
  };

  const handleDelete = async (projectId: string) => {
    await api.deleteProject(projectId);
    setConfirmDeleteId(null);
    await onRefresh();
    setStatusMsg('Project deleted safely.');
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white">Projects & Series Manager</h1>
          <p className="text-xs text-zinc-400">
            Every project has an isolated Character Library & asset folder. Episodes inside a Series share approved characters & voices.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={onOpenNewSeries}
            className="px-3.5 py-2 rounded-lg bg-[#9D4EDD]/20 border border-[#9D4EDD]/40 text-white text-xs font-medium flex items-center gap-1.5 hover:bg-[#9D4EDD]/30"
          >
            <Layers className="w-4 h-4 text-[#9D4EDD]" /> New Series
          </button>
          <button
            onClick={onOpenNewProject}
            className="px-3.5 py-2 rounded-lg bg-[#00F0FF] text-black text-xs font-semibold flex items-center gap-1.5 hover:opacity-90"
          >
            <Plus className="w-4 h-4" /> New Project
          </button>
        </div>
      </div>

      {statusMsg && (
        <div className="p-3 rounded-xl bg-[#00F0FF]/10 border border-[#00F0FF]/30 text-xs text-[#00F0FF] flex items-center justify-between">
          <span>{statusMsg}</span>
          <button onClick={() => setStatusMsg('')} className="text-zinc-400 hover:text-white">Dismiss</button>
        </div>
      )}

      {/* Projects Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {projects.map((p) => {
          const isActive = activeProject?.project_id === p.project_id;
          const styleName = styles.find((s) => s.style_id === p.animation_style_id)?.name || p.animation_style_id;
          return (
            <div
              key={p.project_id}
              className={`studio-panel rounded-xl p-4 transition ${isActive ? 'border-[#00F0FF] shadow-cyan-glow' : ''}`}
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-semibold text-white">{p.name}</h3>
                    {isActive && (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-[#00F0FF]/20 text-[#00F0FF]">
                        ACTIVE
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-zinc-400 mt-0.5">{p.description || p.project_type}</p>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    onClick={() => handleBackup(p.project_id)}
                    title="Create ZIP backup"
                    className="p-1.5 rounded-lg text-zinc-400 hover:text-[#00F0FF] hover:bg-white/5"
                  >
                    <Archive className="w-4 h-4" />
                  </button>
                  {confirmDeleteId === p.project_id ? (
                    <button
                      onClick={() => handleDelete(p.project_id)}
                      className="px-2 py-1 rounded bg-rose-600 text-white text-[11px] font-medium"
                    >
                      Confirm Delete
                    </button>
                  ) : (
                    <button
                      onClick={() => setConfirmDeleteId(p.project_id)}
                      title="Delete project"
                      className="p-1.5 rounded-lg text-zinc-400 hover:text-rose-400 hover:bg-white/5"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mt-3 text-[11px]">
                <div className="bg-black/30 rounded-lg p-2">
                  <div className="text-zinc-500">Style</div>
                  <div className="text-zinc-200 font-medium truncate">{styleName}</div>
                </div>
                <div className="bg-black/30 rounded-lg p-2">
                  <div className="text-zinc-500">Format</div>
                  <div className="text-zinc-200 font-medium">{p.width}×{p.height} ({p.fps}fps)</div>
                </div>
                <div className="bg-black/30 rounded-lg p-2">
                  <div className="text-zinc-500">Characters</div>
                  <div className="text-zinc-200 font-medium">{p.character_count ?? 0} isolated</div>
                </div>
                <div className="bg-black/30 rounded-lg p-2">
                  <div className="text-zinc-500">Scenes / Eps</div>
                  <div className="text-zinc-200 font-medium">{p.scene_count ?? 0} / {p.episode_count ?? 1}</div>
                </div>
              </div>

              <div className="flex items-center justify-between mt-3 pt-3 border-t border-white/5">
                <span className="inline-flex items-center gap-1 text-[11px] text-emerald-400">
                  <ShieldCheck className="w-3.5 h-3.5" /> Isolated Character Library
                </span>
                <button
                  onClick={() => onSelectProject(p.project_id)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1 ${
                    isActive
                      ? 'bg-[#00F0FF]/15 text-[#00F0FF]'
                      : 'bg-white/10 text-white hover:bg-white/15'
                  }`}
                >
                  {isActive ? <><Check className="w-3.5 h-3.5" /> Selected</> : 'Open Project'}
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Episodes Manager for Active Project */}
      {activeProject && (
        <div className="studio-panel rounded-2xl p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold text-white flex items-center gap-2">
                <Film className="w-4 h-4 text-[#9D4EDD]" /> Episodes in "{activeProject.name}"
              </h2>
              <p className="text-xs text-zinc-400">
                All episodes in this project/series reuse the exact same approved Character Bibles and Voice Profiles.
              </p>
            </div>
            {seriesList.some((s) => s.project_id === activeProject.project_id) && (
              <span className="px-2.5 py-1 rounded-full bg-[#9D4EDD]/20 text-[#9D4EDD] text-xs font-medium">
                Series Continuity Active
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {(activeProject.episodes || []).map((ep) => {
              const selected = activeEpisodeId === ep.episode_id;
              return (
                <button
                  key={ep.episode_id}
                  onClick={() => onSelectEpisode(ep.episode_id)}
                  className={`p-3.5 rounded-xl border text-left transition ${
                    selected
                      ? 'border-[#00F0FF] bg-[#00F0FF]/10'
                      : 'border-white/10 bg-[#111115] hover:border-white/25'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-mono text-[#00F0FF]">EPISODE {String(ep.episode_number).padStart(2, '0')}</span>
                    <span className="text-[10px] uppercase text-zinc-400">{ep.status}</span>
                  </div>
                  <div className="text-sm font-semibold text-white mt-1">{ep.title}</div>
                  {ep.synopsis && <div className="text-xs text-zinc-400 mt-1 line-clamp-2">{ep.synopsis}</div>}
                </button>
              );
            })}
          </div>

          <form onSubmit={handleAddEpisode} className="grid grid-cols-1 md:grid-cols-3 gap-3 pt-2 border-t border-white/5">
            <input
              className="studio-input"
              placeholder="New Episode Title (e.g., The Secret Basement)"
              value={newEpTitle}
              onChange={(e) => setNewEpTitle(e.target.value)}
            />
            <input
              className="studio-input"
              placeholder="Episode synopsis (optional)"
              value={newEpSynopsis}
              onChange={(e) => setNewEpSynopsis(e.target.value)}
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-[#9D4EDD] text-white text-xs font-semibold hover:opacity-90 flex items-center justify-center gap-1.5"
            >
              <Plus className="w-4 h-4" /> Add Episode
            </button>
          </form>
        </div>
      )}
    </div>
  );
};
