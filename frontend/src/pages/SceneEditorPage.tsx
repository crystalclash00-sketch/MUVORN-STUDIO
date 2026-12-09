import React, { useEffect, useState } from 'react';
import { Download, Film, Play, Save, Sliders, Subtitles, Volume2, VolumeX } from 'lucide-react';
import { Project, Scene } from '../types/studio';
import { api } from '../api/client';

interface Props {
  project: Project | null;
  activeEpisodeId: string | null;
  scenes: Scene[];
  onRefresh: () => Promise<void>;
  onGoToQueue: () => void;
}

const TRACK_COLORS: Record<string, string> = {
  video: 'bg-cyan-500/25 border-cyan-400/50 text-cyan-200',
  character_animation: 'bg-purple-500/25 border-purple-400/50 text-purple-200',
  dialogue: 'bg-emerald-500/25 border-emerald-400/50 text-emerald-200',
  narration: 'bg-indigo-500/25 border-indigo-400/50 text-indigo-200',
  bgm: 'bg-amber-500/25 border-amber-400/50 text-amber-200',
  sfx: 'bg-rose-500/25 border-rose-400/50 text-rose-200',
  subtitles: 'bg-sky-500/25 border-sky-400/50 text-sky-200',
};

export const SceneEditorPage: React.FC<Props> = ({ project, activeEpisodeId, scenes, onRefresh, onGoToQueue }) => {
  const [timeline, setTimeline] = useState<any>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [resolution, setResolution] = useState('1080p');
  const [aspectRatio, setAspectRatio] = useState('16:9');
  const [fps, setFps] = useState(24);
  const [burnSubs, setBurnSubs] = useState(false);
  const [exportedUrl, setExportedUrl] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState('');
  const [exporting, setExporting] = useState(false);

  const loadTimeline = async () => {
    if (!project) return;
    const tl = await api.getTimeline(project.project_id, activeEpisodeId || undefined);
    setTimeline(tl);
    const firstReady = scenes.find((s) => s.preview_video_url);
    if (firstReady && !previewUrl) setPreviewUrl(firstReady.preview_video_url || null);
  };

  useEffect(() => {
    loadTimeline().catch(() => {});
  }, [project?.project_id, activeEpisodeId, scenes.length]);

  useEffect(() => {
    if (project) {
      setFps(project.fps || 24);
      setAspectRatio(project.orientation === 'PORTRAIT' ? '9:16' : project.orientation === 'SQUARE' ? '1:1' : '16:9');
    }
  }, [project?.project_id]);

  if (!project) {
    return (
      <div className="studio-panel rounded-2xl p-8 text-center text-zinc-400">
        Select a project to open the Timeline Scene Editor & Export Studio.
      </div>
    );
  }

  const updateTrack = (idx: number, patch: any) => {
    if (!timeline) return;
    const tracks = [...timeline.tracks];
    tracks[idx] = { ...tracks[idx], ...patch };
    setTimeline({ ...timeline, tracks });
  };

  const updateSubtitleText = (clipIdx: number, newText: string) => {
    if (!timeline) return;
    const tracks = [...timeline.tracks];
    const subIdx = tracks.findIndex((t: any) => t.track_type === 'subtitles');
    if (subIdx < 0) return;
    const clips = [...tracks[subIdx].clips];
    clips[clipIdx] = { ...clips[clipIdx], text: newText };
    tracks[subIdx] = { ...tracks[subIdx], clips };
    setTimeline({ ...timeline, tracks });
  };

  const handleSaveTimeline = async () => {
    if (!timeline) return;
    await api.saveTimeline(project.project_id, {
      episode_id: activeEpisodeId,
      tracks: timeline.tracks,
    });
    setStatusMsg('Timeline tracks, audio volumes, and subtitles saved.');
  };

  const handleExport = async (syncMode: boolean) => {
    setExporting(true);
    setStatusMsg(syncMode ? 'Rendering & exporting final MP4 master...' : 'Export job queued...');
    try {
      const res = await api.exportProject(project.project_id, {
        episode_id: activeEpisodeId,
        resolution,
        aspect_ratio: aspectRatio,
        fps,
        burn_subtitles: burnSubs,
        sync: syncMode,
      });
      if (res.download_url) {
        setExportedUrl(`${res.download_url}?t=${Date.now()}`);
        setStatusMsg(`Exported ${res.filename} (${res.width}×${res.height} @ ${res.fps}fps)!`);
        await onRefresh();
      } else {
        onGoToQueue();
      }
    } catch (err: any) {
      setStatusMsg(`Export failed: ${err.message}`);
    } finally {
      setExporting(false);
    }
  };

  const subTrack = timeline?.tracks?.find((t: any) => t.track_type === 'subtitles');

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white">Timeline Scene Editor & Export Studio</h1>
          <p className="text-xs text-zinc-400">
            Preview scenes, adjust track volumes, edit subtitles, and export H.264/AAC MP4 locally via FFmpeg.
          </p>
        </div>
        <button
          onClick={handleSaveTimeline}
          className="px-4 py-2 rounded-lg bg-[#00F0FF] text-black text-xs font-semibold flex items-center gap-1.5"
        >
          <Save className="w-3.5 h-3.5" /> Save Timeline & Subtitles
        </button>
      </div>

      {statusMsg && (
        <div className="p-3 rounded-xl bg-[#00F0FF]/10 border border-[#00F0FF]/30 text-xs text-[#00F0FF] flex justify-between">
          <span>{statusMsg}</span>
          <button onClick={() => setStatusMsg('')}>✕</button>
        </div>
      )}

      {/* Preview Player + Export Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 studio-panel rounded-2xl p-4 space-y-3">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span className="font-semibold text-white flex items-center gap-1.5"><Film className="w-4 h-4 text-[#00F0FF]" /> Video Preview Monitor</span>
            <span>Total Duration: {timeline?.total_duration ?? 0}s</span>
          </div>
          {exportedUrl || previewUrl ? (
            <video controls src={exportedUrl || previewUrl || ''} className="w-full rounded-xl bg-black max-h-72" />
          ) : (
            <div className="h-60 rounded-xl bg-black/50 border border-dashed border-white/10 flex items-center justify-center text-xs text-zinc-500">
              Generate a scene in Animation Studio or click Export to render preview.
            </div>
          )}
          <div className="flex flex-wrap gap-2">
            {scenes.map((s) => (
              <button
                key={s.scene_id}
                onClick={() => {
                  setExportedUrl(null);
                  if (s.preview_video_url) setPreviewUrl(`${s.preview_video_url}?t=${Date.now()}`);
                }}
                className="px-2.5 py-1 rounded-lg bg-white/5 border border-white/10 text-[11px] text-zinc-300 hover:border-[#00F0FF] flex items-center gap-1"
              >
                <Play className="w-3 h-3 text-[#00F0FF]" /> S{String(s.scene_number).padStart(2, '0')}
              </button>
            ))}
          </div>
        </div>

        {/* Export Studio */}
        <div className="lg:col-span-5 studio-panel rounded-2xl p-5 space-y-4">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <Sliders className="w-4 h-4 text-[#9D4EDD]" /> Export Studio (MP4 / H.264 / AAC)
          </h2>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Resolution</label>
              <select className="studio-input w-full" value={resolution} onChange={(e) => setResolution(e.target.value)}>
                <option value="720p">720p HD</option>
                <option value="1080p">1080p Full HD</option>
                <option value="4k">4K UHD</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Aspect Ratio</label>
              <select className="studio-input w-full" value={aspectRatio} onChange={(e) => setAspectRatio(e.target.value)}>
                <option value="16:9">16:9 Landscape</option>
                <option value="9:16">9:16 Portrait</option>
                <option value="1:1">1:1 Square</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Frame Rate</label>
              <select className="studio-input w-full" value={fps} onChange={(e) => setFps(Number(e.target.value))}>
                <option value={24}>24 FPS</option>
                <option value={25}>25 FPS</option>
                <option value={30}>30 FPS</option>
                <option value={60}>60 FPS</option>
              </select>
            </div>
            <div className="flex items-end pb-2">
              <label className="flex items-center gap-2 text-xs text-zinc-300 cursor-pointer">
                <input type="checkbox" checked={burnSubs} onChange={(e) => setBurnSubs(e.target.checked)} className="accent-[#00F0FF]" />
                Burn Subtitles
              </label>
            </div>
          </div>

          <div className="flex flex-wrap gap-2 pt-2">
            <button
              onClick={() => handleExport(true)}
              disabled={exporting || scenes.length === 0}
              className="flex-1 px-4 py-2.5 rounded-xl bg-gradient-to-r from-[#00F0FF] to-[#9D4EDD] text-black text-xs font-semibold hover:opacity-90 disabled:opacity-50"
            >
              {exporting ? 'Exporting...' : 'Render & Export Now'}
            </button>
            <button
              onClick={() => handleExport(false)}
              disabled={exporting || scenes.length === 0}
              className="px-3 py-2.5 rounded-xl bg-white/5 border border-white/10 text-xs text-white hover:bg-white/10 disabled:opacity-50"
            >
              Queue Job
            </button>
          </div>

          {exportedUrl && (
            <a
              href={exportedUrl}
              download
              className="w-full py-2 rounded-lg bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 text-xs font-semibold flex items-center justify-center gap-1.5"
            >
              <Download className="w-4 h-4" /> Download Exported MP4
            </a>
          )}
        </div>
      </div>

      {/* 7-Track Timeline */}
      <div className="studio-panel rounded-2xl p-4 space-y-2.5">
        <div className="text-xs font-semibold text-zinc-300 mb-2">Multi-Track Production Timeline</div>
        {(timeline?.tracks || []).map((tr: any, idx: number) => {
          const totalDur = Math.max(10, timeline?.total_duration || 10);
          return (
            <div key={tr.track_type} className="grid grid-cols-12 gap-2 items-center bg-black/35 rounded-xl p-2 border border-white/5">
              <div className="col-span-12 sm:col-span-3 flex items-center justify-between gap-2 pr-2">
                <span className="text-xs font-medium text-zinc-200 truncate">{tr.label}</span>
                <div className="flex items-center gap-1.5">
                  <button
                    onClick={() => updateTrack(idx, { muted: !tr.muted })}
                    className={`p-1 rounded ${tr.muted ? 'text-rose-400' : 'text-zinc-400 hover:text-white'}`}
                  >
                    {tr.muted ? <VolumeX className="w-3.5 h-3.5" /> : <Volume2 className="w-3.5 h-3.5" />}
                  </button>
                  <input
                    type="range"
                    min="0"
                    max="1.5"
                    step="0.05"
                    value={tr.volume}
                    onChange={(e) => updateTrack(idx, { volume: Number(e.target.value) })}
                    className="w-16 accent-[#00F0FF]"
                  />
                </div>
              </div>
              <div className="col-span-12 sm:col-span-9 relative h-9 bg-[#0b0b0f] rounded-lg overflow-hidden border border-white/5">
                {tr.clips.map((c: any) => {
                  const leftPct = (c.start / totalDur) * 100;
                  const widthPct = Math.max(4, (c.duration / totalDur) * 100);
                  return (
                    <div
                      key={c.clip_id}
                      style={{ left: `${leftPct}%`, width: `${Math.min(100 - leftPct, widthPct)}%` }}
                      title={`${c.label || c.text} (${c.start}s - ${(c.start + c.duration).toFixed(1)}s)`}
                      className={`absolute top-1 bottom-1 rounded px-1.5 flex items-center text-[10px] truncate border ${
                        TRACK_COLORS[tr.track_type] || 'bg-zinc-700/40 border-zinc-500/40'
                      }`}
                    >
                      {c.label || c.text}
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>

      {/* Inline Subtitle Editor */}
      {subTrack?.clips?.length > 0 && (
        <div className="studio-panel rounded-2xl p-4 space-y-2">
          <div className="text-xs font-semibold text-white flex items-center gap-1.5">
            <Subtitles className="w-4 h-4 text-[#00F0FF]" /> Subtitle Timing & Text Editor
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2 max-h-52 overflow-y-auto">
            {subTrack.clips.map((c: any, i: number) => (
              <div key={c.clip_id} className="flex items-center gap-2 bg-black/35 rounded-lg p-2">
                <span className="text-[10px] font-mono text-zinc-500 shrink-0">
                  {c.start}s
                </span>
                <input
                  className="studio-input flex-1 text-xs py-1"
                  value={c.text}
                  onChange={(e) => updateSubtitleText(i, e.target.value)}
                />
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
