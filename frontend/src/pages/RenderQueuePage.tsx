import React, { useEffect, useState } from 'react';
import { Download, RefreshCw, XCircle } from 'lucide-react';
import { Project, RenderJob } from '../types/studio';
import { api } from '../api/client';

interface Props {
  project: Project | null;
}

export const RenderQueuePage: React.FC<Props> = ({ project }) => {
  const [jobs, setJobs] = useState<RenderJob[]>([]);

  const load = () => {
    api.listJobs(project?.project_id).then(setJobs).catch(() => {});
  };

  useEffect(() => {
    load();
    const timer = setInterval(load, 2000);
    return () => clearInterval(timer);
  }, [project?.project_id]);

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-white">Render Queue</h1>
          <p className="text-xs text-zinc-400">
            Monitor background scene generation and final MP4 exports. Completed scenes are preserved if a job is cancelled or fails.
          </p>
        </div>
        <button
          onClick={load}
          className="px-3 py-1.5 rounded-lg bg-white/5 border border-white/10 text-xs text-zinc-200 flex items-center gap-1.5 hover:bg-white/10"
        >
          <RefreshCw className="w-3.5 h-3.5 text-[#00F0FF]" /> Refresh
        </button>
      </div>

      {jobs.length === 0 ? (
        <div className="studio-panel rounded-2xl p-8 text-center text-sm text-zinc-400">
          No render jobs queued yet. Start a scene batch or video export from Animation Studio or Scene Editor.
        </div>
      ) : (
        <div className="space-y-3">
          {jobs.map((j) => (
            <div key={j.job_id} className="studio-panel rounded-xl p-4 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-white capitalize">{j.job_type.replace(/_/g, ' ')}</span>
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold uppercase ${
                      j.status === 'completed' ? 'bg-emerald-500/20 text-emerald-300' :
                      j.status === 'running' ? 'bg-[#00F0FF]/20 text-[#00F0FF]' :
                      j.status === 'failed' ? 'bg-rose-500/20 text-rose-300' :
                      j.status === 'cancelled' ? 'bg-amber-500/20 text-amber-300' :
                      'bg-zinc-700 text-zinc-300'
                    }`}>
                      {j.status}
                    </span>
                  </div>
                  <div className="text-xs text-zinc-400 mt-0.5">{j.message}</div>
                </div>

                <div className="flex items-center gap-2">
                  {(j.status === 'queued' || j.status === 'running') && (
                    <button
                      onClick={() => api.cancelJob(j.job_id).then(load)}
                      className="px-3 py-1.5 rounded-lg bg-rose-500/20 border border-rose-500/40 text-rose-300 text-xs flex items-center gap-1"
                    >
                      <XCircle className="w-3.5 h-3.5" /> Cancel
                    </button>
                  )}
                  {j.download_url && j.status === 'completed' && (
                    <a
                      href={j.download_url}
                      download
                      className="px-3 py-1.5 rounded-lg bg-emerald-500 text-black text-xs font-semibold flex items-center gap-1"
                    >
                      <Download className="w-3.5 h-3.5" /> Download MP4
                    </a>
                  )}
                </div>
              </div>

              <div className="w-full h-2 bg-black/50 rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-[#00F0FF] to-[#9D4EDD] transition-all duration-300"
                  style={{ width: `${j.progress}%` }}
                />
              </div>

              {j.error_message && (
                <pre className="p-2 rounded bg-rose-950/40 border border-rose-500/30 text-[11px] text-rose-300 overflow-x-auto">
                  {j.error_message}
                </pre>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
