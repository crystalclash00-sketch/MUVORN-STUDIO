import { useEffect, useState } from 'react';
import {
  Clapperboard,
  FolderKanban,
  Github,
  Home,
  Library,
  ListChecks,
  Mic,
  Settings,
  Sparkles,
  Users,
  Wand2,
} from 'lucide-react';
import { api } from './api/client';
import { AnimationStyle, Character, NavTab, Project, Scene, ScriptRecord, SeriesInfo } from './types/studio';
import { NewProjectModal } from './components/NewProjectModal';
import { HomePage } from './pages/HomePage';
import { ProjectsPage } from './pages/ProjectsPage';
import { AnimationStudioPage } from './pages/AnimationStudioPage';
import { CharacterStudioPage } from './pages/CharacterStudioPage';
import { VoiceStudioPage } from './pages/VoiceStudioPage';
import { SceneEditorPage } from './pages/SceneEditorPage';
import { AssetLibraryPage } from './pages/AssetLibraryPage';
import { RenderQueuePage } from './pages/RenderQueuePage';
import { SettingsPage } from './pages/SettingsPage';
import { GitHubProfileStudioPage } from './pages/GitHubProfileStudioPage';

const NAV_ITEMS: { id: NavTab; label: string; icon: any }[] = [
  { id: 'home', label: 'Home', icon: Home },
  { id: 'projects', label: 'Projects', icon: FolderKanban },
  { id: 'animation', label: 'Animation Studio', icon: Wand2 },
  { id: 'characters', label: 'Character Studio', icon: Users },
  { id: 'voices', label: 'Voice Studio', icon: Mic },
  { id: 'editor', label: 'Scene Editor', icon: Clapperboard },
  { id: 'assets', label: 'Asset Library', icon: Library },
  { id: 'queue', label: 'Render Queue', icon: ListChecks },
  { id: 'settings', label: 'Settings', icon: Settings },
  { id: 'github', label: 'GitHub Studio', icon: Github },
];

export function App() {
  const [tab, setTab] = useState<NavTab>('home');
  const [projects, setProjects] = useState<Project[]>([]);
  const [seriesList, setSeriesList] = useState<SeriesInfo[]>([]);
  const [styles, setStyles] = useState<AnimationStyle[]>([]);
  const [hardware, setHardware] = useState<any>(null);

  const [activeProjectId, setActiveProjectId] = useState<string | null>(() => localStorage.getItem('muvorn_active_project'));
  const [activeProject, setActiveProject] = useState<Project | null>(null);
  const [activeEpisodeId, setActiveEpisodeId] = useState<string | null>(null);

  const [characters, setCharacters] = useState<Character[]>([]);
  const [scenes, setScenes] = useState<Scene[]>([]);
  const [scripts, setScripts] = useState<ScriptRecord[]>([]);
  const [modalMode, setModalMode] = useState<'project' | 'series' | null>(null);

  const refreshGlobal = async () => {
    const [projs, ser, sty] = await Promise.all([api.listProjects(), api.listSeries(), api.listStyles()]);
    setProjects(projs);
    setSeriesList(ser);
    setStyles(sty);
    if (activeProjectId && projs.some((p: Project) => p.project_id === activeProjectId)) {
      await loadProjectWorkspace(activeProjectId, activeEpisodeId);
    } else if (projs.length > 0) {
      await loadProjectWorkspace(projs[0].project_id, null);
    } else {
      setActiveProject(null);
      setCharacters([]);
      setScenes([]);
      setScripts([]);
    }
  };

  const loadProjectWorkspace = async (pid: string, epId: string | null) => {
    localStorage.setItem('muvorn_active_project', pid);
    setActiveProjectId(pid);
    const fullProj: Project = await api.getProject(pid);
    setActiveProject(fullProj);
    const resolvedEp =
      epId && fullProj.episodes?.some((e) => e.episode_id === epId)
        ? epId
        : fullProj.episodes?.[0]?.episode_id || null;
    setActiveEpisodeId(resolvedEp);

    const [chars, scns, scrs] = await Promise.all([
      api.listCharacters(pid),
      api.listScenes(pid, resolvedEp || undefined),
      api.listScripts(pid, resolvedEp || undefined),
    ]);
    setCharacters(chars);
    setScenes(scns);
    setScripts(scrs);
  };

  useEffect(() => {
    api.getHardware().then(setHardware).catch(() => {});
    refreshGlobal().catch(() => {});
  }, []);

  const handleSelectProject = async (pid: string) => {
    await loadProjectWorkspace(pid, null);
  };

  const handleSelectEpisode = async (epId: string) => {
    if (!activeProjectId) return;
    await loadProjectWorkspace(activeProjectId, epId);
  };

  return (
    <div className="min-h-screen bg-[#09090B] text-zinc-100 flex flex-col md:flex-row">
      {/* Sidebar Navigation */}
      <aside className="w-full md:w-64 shrink-0 bg-[#0D0D11] border-b md:border-b-0 md:border-r border-white/10 flex flex-col">
        <div className="p-4 border-b border-white/10 flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#00F0FF] to-[#9D4EDD] flex items-center justify-center text-black font-black shadow-cyan-glow">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-wide text-white">MUVORN STUDIO</div>
            <div className="text-[10px] text-[#00F0FF] uppercase tracking-wider">Local AI Animation</div>
          </div>
        </div>

        {/* Active Project / Episode Switcher */}
        {activeProject && (
          <div className="p-3 border-b border-white/10 bg-black/25 space-y-2">
            <div>
              <div className="text-[10px] uppercase tracking-wider text-zinc-500">Project</div>
              <select
                className="w-full mt-1 bg-[#14141A] border border-white/10 rounded-lg px-2 py-1.5 text-xs text-white"
                value={activeProject.project_id}
                onChange={(e) => handleSelectProject(e.target.value)}
              >
                {projects.map((p) => (
                  <option key={p.project_id} value={p.project_id}>
                    {p.name} ({p.orientation})
                  </option>
                ))}
              </select>
            </div>
            {activeProject.episodes && activeProject.episodes.length > 0 && (
              <div>
                <div className="text-[10px] uppercase tracking-wider text-zinc-500">Episode</div>
                <select
                  className="w-full mt-1 bg-[#14141A] border border-white/10 rounded-lg px-2 py-1.5 text-xs text-zinc-200"
                  value={activeEpisodeId || ''}
                  onChange={(e) => handleSelectEpisode(e.target.value)}
                >
                  {activeProject.episodes.map((ep) => (
                    <option key={ep.episode_id} value={ep.episode_id}>
                      Ep {String(ep.episode_number).padStart(2, '0')}: {ep.title}
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>
        )}

        <nav className="p-2.5 flex md:flex-col gap-1 overflow-x-auto md:overflow-y-auto flex-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setTab(item.id)}
                className={`flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-medium whitespace-nowrap transition ${
                  active
                    ? 'bg-gradient-to-r from-[#00F0FF]/15 to-[#9D4EDD]/15 text-white border border-[#00F0FF]/40'
                    : 'text-zinc-400 hover:text-white hover:bg-white/5 border border-transparent'
                }`}
              >
                <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-[#00F0FF]' : 'text-zinc-500'}`} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="hidden md:block p-3 border-t border-white/10 text-[10px] text-zinc-500">
          Offline Local Engine • No Paid APIs
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 min-w-0 p-4 md:p-7 overflow-y-auto">
        <div className="max-w-7xl mx-auto">
          {tab === 'home' && (
            <HomePage
              projects={projects}
              activeProject={activeProject}
              hardware={hardware}
              onSelectProject={handleSelectProject}
              onOpenNewProject={() => setModalMode('project')}
              onOpenNewSeries={() => setModalMode('series')}
              onNavigate={setTab}
            />
          )}
          {tab === 'projects' && (
            <ProjectsPage
              projects={projects}
              seriesList={seriesList}
              styles={styles}
              activeProject={activeProject}
              activeEpisodeId={activeEpisodeId}
              onSelectProject={handleSelectProject}
              onSelectEpisode={handleSelectEpisode}
              onRefresh={refreshGlobal}
              onOpenNewProject={() => setModalMode('project')}
              onOpenNewSeries={() => setModalMode('series')}
            />
          )}
          {tab === 'animation' && (
            <AnimationStudioPage
              project={activeProject}
              activeEpisodeId={activeEpisodeId}
              styles={styles}
              characters={characters}
              scenes={scenes}
              scripts={scripts}
              onRefresh={refreshGlobal}
              onGoToQueue={() => setTab('queue')}
            />
          )}
          {tab === 'characters' && (
            <CharacterStudioPage project={activeProject} characters={characters} onRefresh={refreshGlobal} />
          )}
          {tab === 'voices' && (
            <VoiceStudioPage project={activeProject} characters={characters} onRefresh={refreshGlobal} />
          )}
          {tab === 'editor' && (
            <SceneEditorPage
              project={activeProject}
              activeEpisodeId={activeEpisodeId}
              scenes={scenes}
              onRefresh={refreshGlobal}
              onGoToQueue={() => setTab('queue')}
            />
          )}
          {tab === 'assets' && <AssetLibraryPage project={activeProject} />}
          {tab === 'queue' && <RenderQueuePage project={activeProject} />}
          {tab === 'settings' && <SettingsPage />}
          {tab === 'github' && <GitHubProfileStudioPage />}
        </div>
      </main>

      {modalMode && (
        <NewProjectModal
          styles={styles}
          mode={modalMode}
          onClose={() => setModalMode(null)}
          onCreated={async (pid) => {
            setModalMode(null);
            await refreshGlobal();
            await handleSelectProject(pid);
            setTab('characters');
          }}
        />
      )}
    </div>
  );
}

export default App;
