import React, { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Cpu, HardDrive, Shield, Wrench } from 'lucide-react';
import { api } from '../api/client';

export const SettingsPage: React.FC = () => {
  const [caps, setCaps] = useState<any>(null);
  const [showAdvanced, setShowAdvanced] = useState(false);

  useEffect(() => {
    api.getCapabilities().then(setCaps).catch(() => {});
  }, []);

  const hw = caps?.hardware;
  const engines: any[] = caps?.animation_engines || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-bold text-white">Settings & Hardware Compatibility</h1>
          <p className="text-xs text-zinc-400">
            Honest local hardware inspection, AMD acceleration status, and modular engine availability.
          </p>
        </div>
        <button
          onClick={() => setShowAdvanced(!showAdvanced)}
          className="px-3 py-1.5 rounded-lg bg-white/5 border border-white/10 text-xs text-zinc-200 flex items-center gap-1.5"
        >
          <Wrench className="w-3.5 h-3.5 text-[#00F0FF]" /> {showAdvanced ? 'Hide Advanced Settings' : 'Advanced Settings'}
        </button>
      </div>

      {/* Hardware Warnings */}
      {(hw?.warnings || []).map((w: string, i: number) => (
        <div key={i} className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs text-amber-200 flex items-start gap-2.5">
          <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
          <span>{w}</span>
        </div>
      ))}

      {/* Hardware Summary */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="studio-panel rounded-xl p-4 space-y-1">
          <div className="text-xs text-zinc-400 flex items-center gap-1.5"><Cpu className="w-3.5 h-3.5 text-[#00F0FF]" /> Processor & RAM</div>
          <div className="text-sm font-semibold text-white">{hw?.cpu?.name || '...'}</div>
          <div className="text-xs text-zinc-400">
            {hw?.cpu?.physical_cores} cores / {hw?.cpu?.logical_cores} threads • {hw?.memory?.total_gb} GB RAM ({hw?.memory?.available_gb} GB free)
          </div>
        </div>
        <div className="studio-panel rounded-xl p-4 space-y-1">
          <div className="text-xs text-zinc-400 flex items-center gap-1.5"><Shield className="w-3.5 h-3.5 text-[#9D4EDD]" /> GPU & Acceleration</div>
          <div className="text-sm font-semibold text-white">{hw?.gpus?.[0]?.name || 'None'}</div>
          <div className="text-xs text-zinc-400">
            VRAM: {hw?.gpus?.[0]?.vram_mb ?? 0} MB • CUDA: Disabled • ROCm Win: Unsupported • CPU Fallback: Active
          </div>
        </div>
        <div className="studio-panel rounded-xl p-4 space-y-1">
          <div className="text-xs text-zinc-400 flex items-center gap-1.5"><HardDrive className="w-3.5 h-3.5 text-emerald-400" /> Storage & Media Tools</div>
          <div className="text-sm font-semibold text-white">{hw?.storage?.free_gb ?? '?'} GB Free ({hw?.storage?.drive})</div>
          <div className="text-xs text-zinc-400">
            FFmpeg: {hw?.tools?.ffmpeg?.installed ? 'Installed' : 'Missing'} • Faster-Whisper: {hw?.tools?.faster_whisper?.installed ? 'Installed' : 'Missing'}
          </div>
        </div>
      </div>

      {/* Modular Animation Engines */}
      <div className="studio-panel rounded-2xl p-5 space-y-3">
        <h2 className="text-sm font-semibold text-white">Modular Animation Engine Capabilities</h2>
        <div className="space-y-2.5">
          {engines.map((eng) => (
            <div key={eng.engine_id} className="bg-black/35 border border-white/10 rounded-xl p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold text-white">{eng.name}</span>
                  <span className="text-[10px] px-2 py-0.5 rounded bg-white/5 text-zinc-400">{eng.category}</span>
                </div>
                <div className="text-xs text-zinc-400 mt-0.5">{eng.description}</div>
                <div className="text-[11px] text-zinc-500 mt-1">{eng.notes}</div>
              </div>
              <span className={`px-2.5 py-1 rounded-full text-[11px] font-semibold shrink-0 flex items-center gap-1 ${
                eng.status === 'ready' ? 'bg-emerald-500/20 text-emerald-300' :
                eng.status === 'hardware_unsupported' ? 'bg-rose-500/20 text-rose-300' :
                'bg-amber-500/20 text-amber-300'
              }`}>
                {eng.status === 'ready' && <CheckCircle2 className="w-3.5 h-3.5" />}
                {eng.status.replace(/_/g, ' ').toUpperCase()}
              </span>
            </div>
          ))}
        </div>
      </div>

      {showAdvanced && (
        <div className="studio-panel rounded-2xl p-5 space-y-3">
          <h2 className="text-sm font-semibold text-white">Advanced Technical Diagnostics</h2>
          <pre className="p-3 rounded-xl bg-black/50 border border-white/10 text-[11px] text-zinc-300 overflow-x-auto max-h-80">
            {JSON.stringify(caps, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
};
