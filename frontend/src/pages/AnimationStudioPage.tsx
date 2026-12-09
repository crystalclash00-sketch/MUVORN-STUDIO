import React, { useEffect, useState } from 'react';
import {
  ArrowDown,
  ArrowUp,
  CheckCircle2,
  Copy,
  FileText,
  Film,
  Palette,
  Play,
  Plus,
  RefreshCw,
  Sparkles,
  Trash2,
  Upload,
  Wand2,
} from 'lucide-react';
import { AnimationStyle, Character, Project, Scene, ScriptRecord } from '../types/studio';
import { api } from '../api/client';

interface Props {
  project: Project | null;
  activeEpisodeId: string | null;
  styles: AnimationStyle[];
  characters: Character[];
  scenes: Scene[];
  scripts: ScriptRecord[];
  onRefresh: () => Promise<void>;
  onGoToQueue: () => void;
}

const SAMPLE_SCRIPT = `# Episode 01: The Strange Visitor

SCENE 01: Town Square - Morning
Location: Town Square
Alex: What is this?
Mia: I think someone left it here.
*Alex examines a wax-sealed letter lying beside the fountain.*
Narrator: As morning light crept over the cobblestones, neither of them knew the letter would unlock the secret of the entire town.

SCENE 02: Secret Basement - Dusk
Location: Secret Basement
*Mia pushes open the heavy wooden door and holds up a lantern.*
Mia (mysterious): Look at those markings on the wall, Alex.
Alex (serious): Stay close. Someone was down here very recently.
`;

export const AnimationStudioPage: React.FC<Props> = ({
  project,
  activeEpisodeId,
  styles,
  characters,
  scenes,
  scripts,
  onRefresh,
  onGoToQueue,
}) => {
  const [subTab, setSubTab] = useState<'script' | 'scenes' | 'style'>('script');
  const [scriptTitle, setScriptTitle] = useState('Episode 01 Script');
  const [scriptContent, setScriptContent] = useState(SAMPLE_SCRIPT);
  const [activeScript, setActiveScript] = useState<ScriptRecord | null>(null);
  const [editingScene, setEditingScene] = useState<Scene | null>(null);
  const [confirmDelId, setConfirmDelId] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState('');
  const [busy, setBusy] = useState(false);

  // Custom style state
  const [customStyleName, setCustomStyleName] = useState('');
  const [customStyleDesc, setCustomStyleDesc] = useState('');

  useEffect(() => {
    if (scripts.length > 0) {
      setActiveScript(scripts[0]);
      setScriptTitle(scripts[0].title);
      setScriptContent(scripts[0].content);
    } else {
      setActiveScript(null);
    }
  }, [project?.project_id, activeEpisodeId, scripts.length]);

  if (!project) {
    return (
      <div className="studio-panel rounded-2xl p-8 text-center text-zinc-400">
        Create or select a project first to enter Animation & Script Studio.
      </div>
    );
  }

  const handleSaveAndAnalyze = async () => {
    setBusy(true);
    setStatusMsg('');
    try {
      const saved = await api.saveScript(project.project_id, {
        episode_id: activeEpisodeId,
        title: scriptTitle.trim() || 'Untitled Script',
        content: scriptContent,
      });
      const analyzed = await api.analyzeScript(saved.script_id);
      setActiveScript(analyzed);
      await onRefresh();
      setStatusMsg(
        `Analyzed "${analyzed.title}" v${analyzed.version}: detected ${analyzed.analysis?.scene_count || 0} scenes & ${(analyzed.analysis?.characters_detected || []).join(', ') || 'no named characters'}. Review and approve below.`
      );
    } finally {
      setBusy(false);
    }
  };

  const handleApproveBreakdown = async () => {
    if (!activeScript) return;
    setBusy(true);
    try {
      const res = await api.approveScriptScenes(activeScript.script_id, {
        episode_id: activeEpisodeId,
        replace_existing: true,
      });
      await onRefresh();
      setSubTab('scenes');
      setStatusMsg(`Approved ${res.scene_count} scenes! Generate individual scenes or the whole episode.`);
    } finally {
      setBusy(false);
    }
  };

  const handleUploadScript = async (file: File | undefined) => {
    if (!file) return;
    const saved = await api.uploadScript(project.project_id, file, activeEpisodeId || undefined);
    const analyzed = await api.analyzeScript(saved.script_id);
    setActiveScript(analyzed);
    setScriptTitle(analyzed.title);
    setScriptContent(analyzed.content);
    await onRefresh();
    setStatusMsg(`Imported "${file.name}" and analyzed ${analyzed.analysis?.scene_count || 0} scenes.`);
  };

  const handleGenerateScene = async (sceneId: string) => {
    setBusy(true);
    setStatusMsg('Generating character TTS, multi-track audio, and animated scene...');
    try {
      await api.generateScene(sceneId, true);
      await onRefresh();
      setStatusMsg('Scene animation generated and ready for preview!');
    } catch (err: any) {
      setStatusMsg(`Scene generation failed: ${err.message}`);
    } finally {
      setBusy(false);
    }
  };

  const handleGenerateAll = async () => {
    await api.generateAllScenes(project.project_id, activeEpisodeId || undefined);
    setStatusMsg('Submitted all scenes to Render Queue!');
    onGoToQueue();
  };

  const handleReorder = async (index: number, dir: -1 | 1) => {
    const target = index + dir;
    if (target < 0 || target >= scenes.length) return;
    const ids = scenes.map((s) => s.scene_id);
    const [moved] = ids.splice(index, 1);
    ids.splice(target, 0, moved);
    await api.reorderScenes(project.project_id, ids);
    await onRefresh();
  };

  const handleStyleSelect = async (styleId: string) => {
    await api.updateProject(project.project_id, { animation_style_id: styleId });
    await onRefresh();
    setStatusMsg('Project animation style updated.');
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white">Animation & Script Studio</h1>
          <p className="text-xs text-zinc-400">
            Active Project: <span className="text-[#00F0FF] font-medium">{project.name}</span> • {project.width}×{project.height} ({project.orientation})
          </p>
        </div>

        <div className="flex bg-[#111115] p-1 rounded-xl border border-white/10">
          {[
            { id: 'script', label: '1. Script Studio', icon: FileText },
            { id: 'scenes', label: `2. Scene Studio (${scenes.length})`, icon: Film },
            { id: 'style', label: '3. Style Engine', icon: Palette },
          ].map((t) => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                onClick={() => setSubTab(t.id as any)}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1.5 transition ${
                  subTab === t.id ? 'bg-[#00F0FF] text-black font-semibold' : 'text-zinc-400 hover:text-white'
                }`}
              >
                <Icon className="w-3.5 h-3.5" /> {t.label}
              </button>
            );
          })}
        </div>
      </div>

      {statusMsg && (
        <div className="p-3 rounded-xl bg-[#00F0FF]/10 border border-[#00F0FF]/30 text-xs text-[#00F0FF] flex items-center justify-between">
          <span>{statusMsg}</span>
          <button onClick={() => setStatusMsg('')} className="text-zinc-400 hover:text-white">✕</button>
        </div>
      )}

      {/* TAB 1: SCRIPT STUDIO */}
      {subTab === 'script' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-6 studio-panel rounded-2xl p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <input
                className="studio-input font-semibold flex-1 min-w-[180px]"
                value={scriptTitle}
                onChange={(e) => setScriptTitle(e.target.value)}
                placeholder="Script Title"
              />
              <label className="cursor-pointer px-3 py-2 rounded-lg bg-white/5 border border-white/10 text-xs text-zinc-200 flex items-center gap-1.5 hover:bg-white/10">
                <Upload className="w-3.5 h-3.5 text-[#00F0FF]" /> Import TXT / MD
                <input type="file" accept=".txt,.md" className="hidden" onChange={(e) => handleUploadScript(e.target.files?.[0])} />
              </label>
            </div>

            <textarea
              className="studio-input w-full h-80 font-mono text-xs leading-relaxed"
              value={scriptContent}
              onChange={(e) => setScriptContent(e.target.value)}
              placeholder="Paste your script here..."
            />

            <div className="flex flex-wrap items-center justify-between gap-2">
              <button
                type="button"
                onClick={() => setScriptContent(SAMPLE_SCRIPT)}
                className="text-xs text-zinc-400 hover:text-[#00F0FF]"
              >
                Load Sample Script
              </button>
              <button
                onClick={handleSaveAndAnalyze}
                disabled={busy}
                className="px-4 py-2 rounded-xl bg-gradient-to-r from-[#00F0FF] to-[#9D4EDD] text-black text-xs font-semibold flex items-center gap-1.5 hover:opacity-90 disabled:opacity-50"
              >
                <Wand2 className="w-3.5 h-3.5" /> {busy ? 'Analyzing...' : 'Save Version & Analyze Script'}
              </button>
            </div>

            {scripts.length > 0 && (
              <div className="pt-3 border-t border-white/5">
                <div className="text-[11px] text-zinc-500 mb-1.5">Saved Script Versions</div>
                <div className="flex flex-wrap gap-1.5">
                  {scripts.map((sc) => (
                    <button
                      key={sc.script_id}
                      onClick={() => {
                        setActiveScript(sc);
                        setScriptTitle(sc.title);
                        setScriptContent(sc.content);
                      }}
                      className={`px-2.5 py-1 rounded-lg text-[11px] border ${
                        activeScript?.script_id === sc.script_id
                          ? 'border-[#00F0FF] bg-[#00F0FF]/10 text-[#00F0FF]'
                          : 'border-white/10 text-zinc-400'
                      }`}
                    >
                      {sc.title} (v{sc.version})
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Structured Scene Breakdown Preview */}
          <div className="lg:col-span-6 studio-panel rounded-2xl p-5 flex flex-col">
            <div className="flex items-center justify-between mb-3">
              <div>
                <h2 className="text-sm font-semibold text-white">Structured Scene Breakdown</h2>
                <p className="text-[11px] text-zinc-400">Original dialogue is preserved verbatim. Approve to populate Scene Studio.</p>
              </div>
              {activeScript?.analysis?.scenes?.length ? (
                <button
                  onClick={handleApproveBreakdown}
                  disabled={busy}
                  className="px-3.5 py-1.5 rounded-lg bg-emerald-500 text-black text-xs font-semibold flex items-center gap-1.5 hover:opacity-90"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" /> Approve Breakdown
                </button>
              ) : null}
            </div>

            {!activeScript?.analysis?.scenes?.length ? (
              <div className="flex-1 flex items-center justify-center text-xs text-zinc-500 text-center p-8 border border-dashed border-white/10 rounded-xl">
                Click "Save Version & Analyze Script" to inspect detected scenes, characters, dialogue, camera shots, and music suggestions.
              </div>
            ) : (
              <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
                <div className="flex flex-wrap gap-2 text-[11px]">
                  <span className="px-2 py-1 rounded bg-white/5 text-zinc-300">
                    Scenes: <b>{activeScript.analysis.scene_count}</b>
                  </span>
                  <span className="px-2 py-1 rounded bg-white/5 text-zinc-300">
                    Cast: <b>{(activeScript.analysis.characters_detected || []).join(', ') || 'None'}</b>
                  </span>
                  <span className="px-2 py-1 rounded bg-white/5 text-zinc-300">
                    Est. Duration: <b>{activeScript.analysis.total_estimated_duration}s</b>
                  </span>
                </div>

                {activeScript.analysis.scenes.map((sc: any, idx: number) => (
                  <div key={idx} className="bg-black/35 border border-white/10 rounded-xl p-3.5 space-y-2 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-[#00F0FF]">
                        SCENE {String(sc.scene_number).padStart(2, '0')} — {sc.title}
                      </span>
                      <span className="text-[11px] text-zinc-400">{sc.duration}s • {sc.music_suggestion}</span>
                    </div>
                    <div className="text-zinc-300">
                      <b>Location:</b> {sc.location} • <b>Characters:</b> {(sc.characters || []).join(', ') || 'None'}
                    </div>
                    <div className="text-zinc-400"><b>Action:</b> {sc.actions}</div>
                    {sc.narration && <div className="text-purple-300 italic"><b>Narration:</b> {sc.narration}</div>}
                    {sc.dialogue?.length > 0 && (
                      <div className="bg-black/40 rounded-lg p-2 space-y-1">
                        {sc.dialogue.map((d: any, i: number) => (
                          <div key={i}>
                            <span className="text-[#00F0FF] font-semibold">{d.speaker}</span>{' '}
                            <span className="text-[10px] text-zinc-500">({d.emotion})</span>: {d.text}
                          </div>
                        ))}
                      </div>
                    )}
                    <div className="text-[11px] text-zinc-500">
                      <b>Camera:</b> {(sc.camera_suggestions || []).join(' • ')}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: SCENE STUDIO */}
      {subTab === 'scenes' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-xs text-zinc-400">
              Generate, preview, edit, reorder, duplicate, or regenerate individual scenes without re-rendering the entire video.
            </div>
            <div className="flex gap-2">
              <button
                onClick={async () => {
                  await api.createScene(project.project_id, {
                    episode_id: activeEpisodeId,
                    title: `Scene ${scenes.length + 1}`,
                    location: 'Town Square',
                    characters: characters.slice(0, 2).map((c) => c.name),
                  });
                  await onRefresh();
                }}
                className="px-3 py-2 rounded-lg bg-white/5 border border-white/10 text-xs text-white flex items-center gap-1.5"
              >
                <Plus className="w-3.5 h-3.5" /> Add Blank Scene
              </button>
              <button
                onClick={handleGenerateAll}
                disabled={scenes.length === 0}
                className="px-4 py-2 rounded-lg bg-gradient-to-r from-[#00F0FF] to-[#9D4EDD] text-black text-xs font-semibold flex items-center gap-1.5 disabled:opacity-50"
              >
                <Sparkles className="w-3.5 h-3.5" /> Generate All Scenes
              </button>
            </div>
          </div>

          {scenes.length === 0 ? (
            <div className="studio-panel rounded-xl p-8 text-center text-xs text-zinc-400">
              No scenes yet. Analyze and approve a script in Script Studio or add a scene manually.
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {scenes.map((sc, idx) => (
                <div key={sc.scene_id} className="studio-panel rounded-xl p-4 space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-mono text-[#00F0FF]">SCENE {String(sc.scene_number).padStart(2, '0')}</span>
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                          sc.status === 'ready' ? 'bg-emerald-500/20 text-emerald-300' :
                          sc.status === 'failed' ? 'bg-rose-500/20 text-rose-300' :
                          'bg-zinc-700/60 text-zinc-300'
                        }`}>
                          {sc.status}
                        </span>
                      </div>
                      <h3 className="font-semibold text-white text-sm mt-0.5">{sc.title}</h3>
                      <div className="text-[11px] text-zinc-400">
                        {sc.location} • {sc.duration}s • Cast: {sc.characters.join(', ') || 'None'}
                      </div>
                    </div>

                    <div className="flex items-center gap-1">
                      <button onClick={() => handleReorder(idx, -1)} className="p-1 text-zinc-400 hover:text-white" title="Move Up"><ArrowUp className="w-3.5 h-3.5" /></button>
                      <button onClick={() => handleReorder(idx, 1)} className="p-1 text-zinc-400 hover:text-white" title="Move Down"><ArrowDown className="w-3.5 h-3.5" /></button>
                      <button
                        onClick={async () => {
                          await api.duplicateScene(sc.scene_id);
                          await onRefresh();
                        }}
                        className="p-1 text-zinc-400 hover:text-[#00F0FF]" title="Duplicate"
                      >
                        <Copy className="w-3.5 h-3.5" />
                      </button>
                      {confirmDelId === sc.scene_id ? (
                        <button
                          onClick={async () => {
                            await api.deleteScene(sc.scene_id);
                            setConfirmDelId(null);
                            await onRefresh();
                          }}
                          className="px-2 py-0.5 rounded bg-rose-600 text-white text-[10px]"
                        >
                          Delete?
                        </button>
                      ) : (
                        <button onClick={() => setConfirmDelId(sc.scene_id)} className="p-1 text-zinc-400 hover:text-rose-400" title="Delete">
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>

                  {sc.error_message && (
                    <div className="p-2 rounded bg-rose-500/15 border border-rose-500/30 text-[11px] text-rose-300">
                      Error: {sc.error_message}
                    </div>
                  )}

                  {sc.preview_video_url ? (
                    <video controls src={`${sc.preview_video_url}?t=${sc.duration}`} className="w-full rounded-lg bg-black max-h-56" />
                  ) : (
                    <div className="h-28 rounded-lg bg-black/40 border border-dashed border-white/10 flex items-center justify-center text-xs text-zinc-500">
                      Preview not generated yet
                    </div>
                  )}

                  <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                    <button
                      onClick={() => setEditingScene(sc)}
                      className="px-3 py-1.5 rounded-lg bg-white/5 border border-white/10 text-xs text-zinc-200 hover:bg-white/10"
                    >
                      Edit Scene
                    </button>
                    <button
                      onClick={() => handleGenerateScene(sc.scene_id)}
                      disabled={busy}
                      className="px-3.5 py-1.5 rounded-lg bg-[#00F0FF] text-black text-xs font-semibold flex items-center gap-1.5 hover:opacity-90 disabled:opacity-50"
                    >
                      {sc.status === 'ready' ? <RefreshCw className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                      {sc.status === 'ready' ? 'Regenerate Scene' : 'Generate Scene'}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Scene Edit Drawer */}
          {editingScene && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
              <div className="studio-panel w-full max-w-xl rounded-2xl p-5 space-y-3 border border-white/15 max-h-[90vh] overflow-y-auto">
                <h3 className="text-base font-semibold text-white">Edit Scene {editingScene.scene_number}</h3>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="text-[11px] text-zinc-400">Title</label>
                    <input className="studio-input w-full" value={editingScene.title} onChange={(e) => setEditingScene({ ...editingScene, title: e.target.value })} />
                  </div>
                  <div>
                    <label className="text-[11px] text-zinc-400">Location</label>
                    <input className="studio-input w-full" value={editingScene.location} onChange={(e) => setEditingScene({ ...editingScene, location: e.target.value })} />
                  </div>
                </div>
                <div>
                  <label className="text-[11px] text-zinc-400">Assigned Characters (comma-separated)</label>
                  <input
                    className="studio-input w-full"
                    value={editingScene.characters.join(', ')}
                    onChange={(e) => setEditingScene({ ...editingScene, characters: e.target.value.split(',').map((s) => s.trim()).filter(Boolean) })}
                  />
                </div>
                <div>
                  <label className="text-[11px] text-zinc-400">Actions</label>
                  <textarea className="studio-input w-full h-16" value={editingScene.actions} onChange={(e) => setEditingScene({ ...editingScene, actions: e.target.value })} />
                </div>
                <div>
                  <label className="text-[11px] text-zinc-400">Narration</label>
                  <textarea className="studio-input w-full h-16" value={editingScene.narration} onChange={(e) => setEditingScene({ ...editingScene, narration: e.target.value })} />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="text-[11px] text-zinc-400">Duration (sec)</label>
                    <input type="number" step="0.5" className="studio-input w-full" value={editingScene.duration} onChange={(e) => setEditingScene({ ...editingScene, duration: Number(e.target.value) })} />
                  </div>
                  <div>
                    <label className="text-[11px] text-zinc-400">Transition</label>
                    <select
                      className="studio-input w-full"
                      value={editingScene.transition_settings?.type || 'cut'}
                      onChange={(e) => setEditingScene({ ...editingScene, transition_settings: { ...editingScene.transition_settings, type: e.target.value } })}
                    >
                      <option value="cut">Cut</option>
                      <option value="fade">Fade</option>
                      <option value="dissolve">Dissolve</option>
                    </select>
                  </div>
                </div>
                <div className="flex justify-end gap-2 pt-2">
                  <button onClick={() => setEditingScene(null)} className="px-3 py-1.5 text-xs text-zinc-400">Cancel</button>
                  <button
                    onClick={async () => {
                      await api.updateScene(editingScene.scene_id, {
                        title: editingScene.title,
                        location: editingScene.location,
                        characters: editingScene.characters,
                        actions: editingScene.actions,
                        narration: editingScene.narration,
                        duration: editingScene.duration,
                        transition_settings: editingScene.transition_settings,
                      });
                      setEditingScene(null);
                      await onRefresh();
                    }}
                    className="px-4 py-2 rounded-lg bg-[#00F0FF] text-black text-xs font-semibold"
                  >
                    Save Scene Changes
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: ANIMATION STYLE ENGINE */}
      {subTab === 'style' && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
            {styles.map((s) => {
              const selected = project.animation_style_id === s.style_id;
              return (
                <div
                  key={s.style_id}
                  onClick={() => handleStyleSelect(s.style_id)}
                  className={`studio-panel rounded-xl p-4 cursor-pointer transition ${
                    selected ? 'border-[#00F0FF] shadow-cyan-glow' : 'hover:border-white/25'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold text-white">{s.name}</span>
                    {selected && <span className="text-[10px] px-2 py-0.5 rounded bg-[#00F0FF]/20 text-[#00F0FF]">ACTIVE</span>}
                  </div>
                  <p className="text-xs text-zinc-400 mt-1.5">{s.description}</p>
                  <div className="flex gap-1.5 mt-3">
                    {s.color_palette.map((c, i) => (
                      <span key={i} className="w-4 h-4 rounded-full border border-white/20" style={{ backgroundColor: c }} />
                    ))}
                  </div>
                  <div className="text-[10px] text-zinc-500 mt-2 pt-2 border-t border-white/5">
                    {s.lighting_preferences}
                  </div>
                </div>
              );
            })}
          </div>

          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (!customStyleName.trim()) return;
              const created = await api.createStyle({
                name: customStyleName.trim(),
                description: customStyleDesc.trim(),
                lighting_preferences: 'Custom studio lighting',
                camera_language: 'Custom framing',
              });
              setCustomStyleName('');
              setCustomStyleDesc('');
              await handleStyleSelect(created.style_id);
            }}
            className="studio-panel rounded-xl p-4 flex flex-wrap gap-3 items-end"
          >
            <div className="flex-1 min-w-[180px]">
              <label className="block text-[11px] text-zinc-400 mb-1">Create Custom Style</label>
              <input className="studio-input w-full" placeholder="Custom style name" value={customStyleName} onChange={(e) => setCustomStyleName(e.target.value)} />
            </div>
            <div className="flex-[2] min-w-[220px]">
              <label className="block text-[11px] text-zinc-400 mb-1">Visual & Lighting Description</label>
              <input className="studio-input w-full" placeholder="Color mood, outlines, camera style..." value={customStyleDesc} onChange={(e) => setCustomStyleDesc(e.target.value)} />
            </div>
            <button type="submit" className="px-4 py-2 rounded-lg bg-[#9D4EDD] text-white text-xs font-semibold">
              Save Custom Style
            </button>
          </form>
        </div>
      )}
    </div>
  );
};
