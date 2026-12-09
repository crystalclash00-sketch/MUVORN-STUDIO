import React, { useEffect, useState } from 'react';
import { FolderOpen, Music, Package, Upload } from 'lucide-react';
import { Project } from '../types/studio';
import { api } from '../api/client';

interface Props {
  project: Project | null;
}

export const AssetLibraryPage: React.FC<Props> = ({ project }) => {
  const [data, setData] = useState<any>(null);
  const [assetType, setAssetType] = useState('background');

  const refresh = () => {
    api.listAssets(project?.project_id).then(setData).catch(() => {});
  };

  useEffect(() => {
    refresh();
  }, [project?.project_id]);

  const handleUpload = async (file: File | undefined) => {
    if (!project || !file) return;
    await api.uploadAsset(project.project_id, assetType, file);
    refresh();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white">Asset Library</h1>
          <p className="text-xs text-zinc-400">
            Built-in offline BGM/SFX, reusable local models, and isolated project media assets.
          </p>
        </div>
        {project && (
          <div className="flex items-center gap-2">
            <select className="studio-input text-xs" value={assetType} onChange={(e) => setAssetType(e.target.value)}>
              <option value="background">Background Image</option>
              <option value="audio">Audio / BGM / SFX</option>
              <option value="reference">Reference Image</option>
            </select>
            <label className="cursor-pointer px-3.5 py-2 rounded-lg bg-[#00F0FF] text-black text-xs font-semibold flex items-center gap-1.5">
              <Upload className="w-3.5 h-3.5" /> Upload to Project
              <input type="file" className="hidden" onChange={(e) => handleUpload(e.target.files?.[0])} />
            </label>
          </div>
        )}
      </div>

      {/* Built-in Procedural BGM */}
      <div className="studio-panel rounded-2xl p-5 space-y-3">
        <h2 className="text-sm font-semibold text-white flex items-center gap-2">
          <Music className="w-4 h-4 text-[#00F0FF]" /> Built-In Royalty-Free Procedural BGM Stems
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {(data?.builtin_bgm || []).map((b: any) => (
            <div key={b.name} className="bg-black/35 border border-white/10 rounded-xl p-3 space-y-2">
              <div className="text-xs font-semibold text-white capitalize">{b.mood} Ambience</div>
              <audio controls src={b.url} className="w-full h-8" />
            </div>
          ))}
        </div>
      </div>

      {/* Project Isolated Assets */}
      <div className="studio-panel rounded-2xl p-5 space-y-3">
        <h2 className="text-sm font-semibold text-white flex items-center gap-2">
          <FolderOpen className="w-4 h-4 text-[#9D4EDD]" /> Project Assets {project ? `(${project.name})` : ''}
        </h2>
        {!project ? (
          <div className="text-xs text-zinc-400">Select a project to view or upload isolated project assets.</div>
        ) : (data?.project_assets || []).length === 0 ? (
          <div className="text-xs text-zinc-400">No custom uploaded assets in this project yet.</div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
            {data.project_assets.map((a: any) => (
              <div key={a.asset_id} className="bg-black/35 border border-white/10 rounded-xl p-3">
                <div className="text-xs font-semibold text-white truncate">{a.name}</div>
                <div className="text-[10px] text-[#00F0FF] uppercase mt-0.5">{a.asset_type}</div>
                <a href={a.url} target="_blank" rel="noreferrer" className="text-[11px] text-zinc-400 hover:text-white mt-2 inline-block">
                  Open File →
                </a>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Shared Local Models */}
      <div className="studio-panel rounded-2xl p-5 space-y-2">
        <h2 className="text-sm font-semibold text-white flex items-center gap-2">
          <Package className="w-4 h-4 text-emerald-400" /> Shared Local Models (Reused Across Projects, Outside Git)
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <div className="bg-black/35 rounded-xl p-3 border border-white/10">
            <div className="text-zinc-400">Piper TTS (.onnx)</div>
            <div className="text-white mt-1">{(data?.shared_models?.piper || []).join(', ') || 'None placed in models/piper/'}</div>
          </div>
          <div className="bg-black/35 rounded-xl p-3 border border-white/10">
            <div className="text-zinc-400">Kokoro ONNX</div>
            <div className="text-white mt-1">{(data?.shared_models?.kokoro || []).join(', ') || 'None placed in models/kokoro/'}</div>
          </div>
          <div className="bg-black/35 rounded-xl p-3 border border-white/10">
            <div className="text-zinc-400">Whisper Local</div>
            <div className="text-white mt-1">{(data?.shared_models?.whisper || []).join(', ') || 'Auto-downloads on demand'}</div>
          </div>
        </div>
      </div>
    </div>
  );
};
