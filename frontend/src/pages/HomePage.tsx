import React from 'react';
import {
  Clapperboard,
  Cpu,
  FileText,
  FolderOpen,
  Layers,
  ListChecks,
  Mic,
  Plus,
  Sparkles,
  Users,
} from 'lucide-react';
import { NavTab, Project } from '../types/studio';

interface Props {
  projects: Project[];
  activeProject: Project | null;
  hardware: any;
  onSelectProject: (id: string) => void;
  onOpenNewProject: () => void;
  onOpenNewSeries: () => void;
  onNavigate: (tab: NavTab) => void;
}

export const HomePage: React.FC<Props> = ({
  projects,
  activeProject,
  hardware,
  onSelectProject,
  onOpenNewProject,
  onOpenNewSeries,
  onNavigate,
}) => {
  const quickTools: { id: NavTab; title: string; desc: string; icon: any; accent: string }[] = [
    { id: 'characters', title: 'Character Studio', desc: 'Character Bible, turnarounds, reference locks', icon: Users, accent: 'text-[#00F0FF]' },
    { id: 'animation', title: 'Script & Animation Studio', desc: 'Analyze scripts, approve scenes, animate', icon: FileText, accent: 'text-[#9D4EDD]' },
    { id: 'voices', title: 'Voice Studio', desc: 'Local TTS voices, emotions, auditioning', icon: Mic, accent: 'text-emerald-400' },
    { id: 'editor', title: 'Scene Editor & Export', desc: 'Multi-track timeline, subtitles, MP4 render', icon: Clapperboard, accent: 'text-amber-400' },
    { id: 'queue', title: 'Render Queue', desc: 'Track background generation & export jobs', icon: ListChecks, accent: 'text-sky-400' },
    { id: 'projects', title: 'Projects & Series', desc: 'Manage episodes, isolation, backups', icon: Layers, accent: 'text-rose-400' },
  ];

  return (
    <div className="space-y-6">
      {/* Hero Banner */}
      <div className="studio-panel rounded-2xl p-6 md:p-8 relative overflow-hidden">
        <div className="absolute -right-24 -top-24 w-72 h-72 rounded-full bg-[#00F0FF]/10 blur-3xl pointer-events-none" />
        <div className="absolute -left-16 -bottom-24 w-72 h-72 rounded-full bg-[#9D4EDD]/15 blur-3xl pointer-events-none" />
        <div className="relative flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#00F0FF]/10 border border-[#00F0FF]/25 text-[#00F0FF] text-xs font-medium mb-3">
              <Sparkles className="w-3.5 h-3.5" /> Local-First AI Animation Production Studio
            </div>
            <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-white">
              MUVORN STUDIO
            </h1>
            <p className="text-sm text-zinc-400 mt-1.5 max-w-2xl">
              Write or paste your script, lock consistent Character Bibles, assign local character voices,
              generate animated scenes, edit on the multi-track timeline, and export MP4 videos offline.
            </p>
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              onClick={onOpenNewProject}
              className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-[#00F0FF] to-[#9D4EDD] text-black font-semibold text-sm flex items-center gap-2 hover:opacity-90 transition shadow-cyan-glow"
            >
              <Plus className="w-4 h-4" /> New Project
            </button>
            <button
              onClick={onOpenNewSeries}
              className="px-4 py-2.5 rounded-xl bg-[#16161C] border border-[#9D4EDD]/40 text-white font-medium text-sm flex items-center gap-2 hover:bg-[#9D4EDD]/15 transition"
            >
              <Layers className="w-4 h-4 text-[#9D4EDD]" /> Create Series
            </button>
            <button
              onClick={() => onNavigate('projects')}
              className="px-4 py-2.5 rounded-xl bg-[#16161C] border border-white/10 text-zinc-200 font-medium text-sm flex items-center gap-2 hover:bg-white/5 transition"
            >
              <FolderOpen className="w-4 h-4 text-[#00F0FF]" /> Open Project
            </button>
          </div>
        </div>
      </div>

      {/* Active Hardware + Active Project summary */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="studio-panel rounded-xl p-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-[#00F0FF]/10 text-[#00F0FF]">
              <Cpu className="w-5 h-5" />
            </div>
            <div>
              <div className="text-xs text-zinc-400">Detected Local Hardware</div>
              <div className="text-sm font-medium text-white">
                {hardware?.cpu?.name || 'Inspecting CPU...'}
              </div>
              <div className="text-xs text-zinc-500">
                {hardware?.gpus?.[0]?.name || 'GPU'} • {hardware?.memory?.total_gb ?? '?'} GB RAM •{' '}
                {hardware?.tools?.ffmpeg?.installed ? 'FFmpeg Ready' : 'FFmpeg Missing'}
              </div>
            </div>
          </div>
          <button onClick={() => onNavigate('settings')} className="text-xs text-[#00F0FF] hover:underline">
            Compatibility →
          </button>
        </div>

        <div className="studio-panel rounded-xl p-4 flex items-center justify-between">
          <div>
            <div className="text-xs text-zinc-400">Active Workspace Project</div>
            {activeProject ? (
              <>
                <div className="text-sm font-semibold text-white">{activeProject.name}</div>
                <div className="text-xs text-zinc-500">
                  {activeProject.project_type} • {activeProject.width}×{activeProject.height} ({activeProject.orientation}) • {activeProject.fps} FPS
                </div>
              </>
            ) : (
              <div className="text-sm text-zinc-400">No project selected yet — create or open one to begin.</div>
            )}
          </div>
          {activeProject && (
            <button
              onClick={() => onNavigate('animation')}
              className="px-3 py-1.5 rounded-lg bg-[#00F0FF]/15 text-[#00F0FF] text-xs font-medium hover:bg-[#00F0FF]/25"
            >
              Open Studio
            </button>
          )}
        </div>
      </div>

      {/* Quick Studio Launchers */}
      <div>
        <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-400 mb-3">Studio Modules</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {quickTools.map((tool) => {
            const Icon = tool.icon;
            return (
              <button
                key={tool.id}
                onClick={() => onNavigate(tool.id)}
                className="studio-panel rounded-xl p-4 text-left hover:border-[#00F0FF]/40 transition group"
              >
                <div className="flex items-center gap-3">
                  <div className={`p-2 rounded-lg bg-white/5 ${tool.accent} group-hover:scale-105 transition`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-white">{tool.title}</div>
                    <div className="text-xs text-zinc-400 mt-0.5">{tool.desc}</div>
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Recent Projects */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-400">Recent Projects</h2>
          <span className="text-xs text-zinc-500">{projects.length} local project(s)</span>
        </div>
        {projects.length === 0 ? (
          <div className="studio-panel rounded-xl p-8 text-center text-sm text-zinc-400">
            No projects yet. Click <span className="text-[#00F0FF] font-medium">New Project</span> or{' '}
            <span className="text-[#9D4EDD] font-medium">Create Series</span> above to start producing.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {projects.slice(0, 6).map((p) => (
              <div
                key={p.project_id}
                onClick={() => {
                  onSelectProject(p.project_id);
                  onNavigate('animation');
                }}
                className={`studio-panel rounded-xl p-4 cursor-pointer transition hover:border-[#00F0FF]/50 ${
                  activeProject?.project_id === p.project_id ? 'border-[#00F0FF] shadow-cyan-glow' : ''
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="font-semibold text-white truncate">{p.name}</div>
                  <span className="px-2 py-0.5 rounded text-[10px] font-medium bg-white/5 text-zinc-300 shrink-0">
                    {p.orientation}
                  </span>
                </div>
                <p className="text-xs text-zinc-400 mt-1 line-clamp-2">{p.description || p.project_type}</p>
                <div className="flex items-center gap-3 text-[11px] text-zinc-500 mt-3 pt-2 border-t border-white/5">
                  <span>{p.width}×{p.height}</span>
                  <span>{p.character_count ?? 0} chars</span>
                  <span>{p.scene_count ?? 0} scenes</span>
                  <span>{p.episode_count ?? 1} ep</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
