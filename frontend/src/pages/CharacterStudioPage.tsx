import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  History,
  Lock,
  Plus,
  RefreshCw,
  ShieldAlert,
  Trash2,
  Unlock,
  Upload,
  UserCheck,
} from 'lucide-react';
import { Character, Project } from '../types/studio';
import { api } from '../api/client';

interface Props {
  project: Project | null;
  characters: Character[];
  onRefresh: () => Promise<void>;
}

export const CharacterStudioPage: React.FC<Props> = ({ project, characters, onRefresh }) => {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [versions, setVersions] = useState<any[]>([]);
  const [showNewForm, setShowNewForm] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  // New Character state
  const [newChar, setNewChar] = useState({
    name: '',
    description: '',
    age_category: 'Young Adult',
    personality: '',
    hair_style: 'Medium tousled',
    hair_color: '#2A1F1D',
    eye_color: '#38BDF8',
    skin_tone: '#F1C7A8',
    clothing: 'Teal adventure jacket and dark trousers',
    outfit_specs: '',
    accessories: '',
    height_proportions: '1.0',
    body_proportions: 'Balanced',
    default_expressions: 'neutral, happy, surprised, determined',
    speaking_style: 'Natural conversational',
    dialogue_preferences: '',
  });

  // Selected character edit buffer
  const selected = characters.find((c) => c.character_id === selectedId) || characters[0] || null;
  const [editForm, setEditForm] = useState<Partial<Character>>({});
  const [changeNote, setChangeNote] = useState('Intentional appearance update');
  const [visualStyle, setVisualStyle] = useState('Cinematic 3D animation');
  const [promptCopied, setPromptCopied] = useState(false);

  useEffect(() => {
    if (selected) {
      setSelectedId(selected.character_id);
      setEditForm({ ...selected });
      api.listCharacterVersions(selected.character_id).then(setVersions).catch(() => setVersions([]));
    } else {
      setVersions([]);
    }
  }, [selected?.character_id, characters.length]);

  if (!project) {
    return (
      <div className="studio-panel rounded-2xl p-8 text-center text-zinc-400">
        Select or create a project first to manage its isolated Character Bible.
      </div>
    );
  }

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newChar.name.trim()) return;
    setError('');
    const created = await api.createCharacter(project.project_id, {
      ...newChar,
      auto_generate_references: true,
    });
    setShowNewForm(false);
    setNewChar({ ...newChar, name: '', description: '', personality: '' });
    await onRefresh();
    setSelectedId(created.character_id);
    setNotice(`Created Character Bible for "${created.name}" with Front/Side/Back/Face reference assets.`);
  };

  const handleSaveChanges = async (allowOverride = false) => {
    if (!selected) return;
    setError('');
    setNotice('');
    try {
      await api.updateCharacter(selected.character_id, {
        name: editForm.name,
        description: editForm.description,
        age_category: editForm.age_category,
        personality: editForm.personality,
        hair_style: editForm.hair_style,
        hair_color: editForm.hair_color,
        eye_color: editForm.eye_color,
        skin_tone: editForm.skin_tone,
        outfit_specs: editForm.outfit_specs,
        clothing: editForm.clothing,
        accessories: editForm.accessories,
        height_proportions: editForm.height_proportions,
        body_proportions: editForm.body_proportions,
        default_expressions: editForm.default_expressions,
        speaking_style: editForm.speaking_style,
        dialogue_preferences: editForm.dialogue_preferences,
        allow_locked_override: allowOverride,
        change_note: changeNote,
      });
      await api.regenerateCharacterRefs(selected.character_id);
      await onRefresh();
      api.listCharacterVersions(selected.character_id).then(setVersions);
      setNotice('Character Bible updated and version snapshot saved.');
    } catch (err: any) {
      setError(err.message || 'Update blocked by consistency lock.');
    }
  };

  const handleApprove = async () => {
    if (!selected) return;
    await api.approveCharacter(selected.character_id);
    await onRefresh();
    api.listCharacterVersions(selected.character_id).then(setVersions);
    setNotice(`"${selected.name}" approved and locked for cross-scene & cross-episode consistency.`);
  };

  const handleToggleLock = async () => {
    if (!selected) return;
    await api.lockCharacter(selected.character_id, !selected.is_locked);
    await onRefresh();
  };

  const handleUploadSlot = async (slot: string, file: File | undefined) => {
    if (!selected || !file) return;
    await api.uploadCharacterRef(selected.character_id, slot, file);
    await onRefresh();
    setNotice(`Uploaded custom reference image to ${slot}.`);
  };

  const refUrl = (rel: string) =>
    rel ? `/media/projects/${project.project_id}/${rel}?t=${selected?.version || 1}` : '';

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white">Character Studio & Character Bible</h1>
          <p className="text-xs text-zinc-400">
            Project-isolated Character Library for <span className="text-[#00F0FF]">{project.name}</span>. Approved characters stay locked across scenes and episodes.
          </p>
        </div>
        <button
          onClick={() => setShowNewForm(!showNewForm)}
          className="px-4 py-2 rounded-xl bg-gradient-to-r from-[#00F0FF] to-[#9D4EDD] text-black text-xs font-semibold flex items-center gap-1.5"
        >
          <Plus className="w-4 h-4" /> New Character
        </button>
      </div>

      {notice && (
        <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-300 flex justify-between">
          <span>{notice}</span>
          <button onClick={() => setNotice('')}>✕</button>
        </div>
      )}
      {error && (
        <div className="p-3 rounded-xl bg-amber-500/15 border border-amber-500/40 text-xs text-amber-200 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" />
            <span>{error}</span>
          </div>
          <button
            onClick={() => handleSaveChanges(true)}
            className="px-3 py-1 rounded bg-amber-500 text-black font-semibold shrink-0"
          >
            Approve Intentional New Version
          </button>
        </div>
      )}

      {showNewForm && (
        <form onSubmit={handleCreate} className="studio-panel rounded-2xl p-5 space-y-4 border border-[#00F0FF]/30">
          <h2 className="text-sm font-semibold text-white">Create Character Bible</h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <input className="studio-input" placeholder="Character Name (e.g., Alex)" value={newChar.name} onChange={(e) => setNewChar({ ...newChar, name: e.target.value })} required />
            <input className="studio-input" placeholder="Age Category (e.g., Teen, Adult)" value={newChar.age_category} onChange={(e) => setNewChar({ ...newChar, age_category: e.target.value })} />
            <input className="studio-input" placeholder="Personality (e.g., Curious, brave)" value={newChar.personality} onChange={(e) => setNewChar({ ...newChar, personality: e.target.value })} />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input className="studio-input" placeholder="Description" value={newChar.description} onChange={(e) => setNewChar({ ...newChar, description: e.target.value })} />
            <input className="studio-input" placeholder="Clothing & Outfit Specs (e.g., Navy hoodie, satchel)" value={newChar.clothing} onChange={(e) => setNewChar({ ...newChar, clothing: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 items-center">
            <input className="studio-input" placeholder="Hair style" value={newChar.hair_style} onChange={(e) => setNewChar({ ...newChar, hair_style: e.target.value })} />
            <label className="text-xs text-zinc-400 flex items-center gap-2">Hair <input type="color" value={newChar.hair_color} onChange={(e) => setNewChar({ ...newChar, hair_color: e.target.value })} /></label>
            <label className="text-xs text-zinc-400 flex items-center gap-2">Eyes <input type="color" value={newChar.eye_color} onChange={(e) => setNewChar({ ...newChar, eye_color: e.target.value })} /></label>
            <label className="text-xs text-zinc-400 flex items-center gap-2">Skin <input type="color" value={newChar.skin_tone} onChange={(e) => setNewChar({ ...newChar, skin_tone: e.target.value })} /></label>
            <input className="studio-input" placeholder="Accessories (glasses, scarf)" value={newChar.accessories} onChange={(e) => setNewChar({ ...newChar, accessories: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setShowNewForm(false)} className="px-3 py-1.5 text-xs text-zinc-400">Cancel</button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-[#00F0FF] text-black text-xs font-semibold">
              Create & Generate Reference Sheet
            </button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Character Roster */}
        <div className="lg:col-span-3 space-y-2">
          {characters.length === 0 ? (
            <div className="studio-panel rounded-xl p-5 text-xs text-zinc-400 text-center">
              No characters in this project yet. Click <b>New Character</b> to build your cast.
            </div>
          ) : (
            characters.map((c) => (
              <button
                key={c.character_id}
                onClick={() => setSelectedId(c.character_id)}
                className={`w-full p-3 rounded-xl border text-left flex items-center gap-3 transition ${
                  selected?.character_id === c.character_id
                    ? 'border-[#00F0FF] bg-[#00F0FF]/10'
                    : 'border-white/10 bg-[#111115] hover:border-white/25'
                }`}
              >
                {c.face_reference ? (
                  <img
                    src={`/media/projects/${project.project_id}/${c.face_reference}?v=${c.version}`}
                    alt={c.name}
                    className="w-11 h-11 rounded-lg object-cover border border-white/15 bg-black"
                  />
                ) : (
                  <div className="w-11 h-11 rounded-lg bg-zinc-800 flex items-center justify-center text-xs font-bold">{c.name[0]}</div>
                )}
                <div className="min-w-0 flex-1">
                  <div className="text-sm font-semibold text-white truncate flex items-center gap-1.5">
                    {c.name}
                    {c.is_approved ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" /> : null}
                  </div>
                  <div className="text-[11px] text-zinc-400 truncate">v{c.version} • {c.is_locked ? 'Locked' : 'Unlocked'}</div>
                </div>
              </button>
            ))
          )}
        </div>

        {/* Character Bible Detail */}
        {selected && (
          <div className="lg:col-span-9 space-y-4">
            {/* Reference Views Panel */}
            <div className="studio-panel rounded-2xl p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-lg font-bold text-white">{selected.name}</h2>
                    <span className="text-[11px] font-mono text-zinc-500">{selected.character_id}</span>
                    <span className="px-2 py-0.5 rounded-full text-[10px] bg-[#9D4EDD]/20 text-[#9D4EDD]">
                      v{selected.version}
                    </span>
                    {selected.is_approved ? (
                      <span className="px-2 py-0.5 rounded-full text-[10px] bg-emerald-500/20 text-emerald-300">Approved</span>
                    ) : (
                      <span className="px-2 py-0.5 rounded-full text-[10px] bg-amber-500/20 text-amber-300">Draft</span>
                    )}
                  </div>
                  <p className="text-xs text-zinc-400 mt-0.5">
                    Consistency Note: MUVORN locks approved reference sheets and renders characters directly from this Character Bible.
                  </p>
                </div>

                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={handleToggleLock}
                    className="px-3 py-1.5 rounded-lg bg-white/5 border border-white/10 text-xs text-zinc-200 flex items-center gap-1.5"
                  >
                    {selected.is_locked ? <><Lock className="w-3.5 h-3.5 text-[#00F0FF]" /> Locked</> : <><Unlock className="w-3.5 h-3.5 text-amber-400" /> Unlocked</>}
                  </button>
                  <button
                    onClick={async () => {
                      await api.regenerateCharacterRefs(selected.character_id);
                      await onRefresh();
                      setNotice('Regenerated procedural reference turnaround sheet in current project style.');
                    }}
                    className="px-3 py-1.5 rounded-lg bg-white/5 border border-white/10 text-xs text-zinc-200 flex items-center gap-1.5 hover:bg-white/10"
                  >
                    <RefreshCw className="w-3.5 h-3.5 text-[#00F0FF]" /> Regenerate Sheet
                  </button>
                  <button
                    onClick={handleApprove}
                    className="px-3.5 py-1.5 rounded-lg bg-emerald-500 text-black text-xs font-semibold flex items-center gap-1.5 hover:opacity-90"
                  >
                    <UserCheck className="w-3.5 h-3.5" /> Approve & Lock
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {[
                  { slot: 'face_reference', label: 'Face Reference', val: selected.face_reference },
                  { slot: 'front_view', label: 'Front View', val: selected.front_view },
                  { slot: 'side_view', label: 'Side View', val: selected.side_view },
                  { slot: 'back_view', label: 'Back View', val: selected.back_view },
                ].map((item) => (
                  <div key={item.slot} className="bg-black/40 border border-white/10 rounded-xl p-2 flex flex-col">
                    <div className="text-[11px] font-medium text-zinc-400 mb-1.5">{item.label}</div>
                    <div className="aspect-[3/4] bg-[#0e0e13] rounded-lg overflow-hidden flex items-center justify-center mb-2">
                      {item.val ? (
                        <img src={refUrl(item.val)} alt={item.label} className="w-full h-full object-contain" />
                      ) : (
                        <span className="text-[11px] text-zinc-600">No asset</span>
                      )}
                    </div>
                    <label className="cursor-pointer text-[11px] text-center py-1 rounded bg-white/5 hover:bg-white/10 text-zinc-300 flex items-center justify-center gap-1">
                      <Upload className="w-3 h-3" /> Upload Custom
                      <input
                        type="file"
                        accept="image/*"
                        className="hidden"
                        onChange={(e) => handleUploadSlot(item.slot, e.target.files?.[0])}
                      />
                    </label>
                  </div>
                ))}
              </div>
            </div>

            {/* Consistent visual design brief */}
            <div className="studio-panel rounded-2xl p-5 space-y-3 border border-[#9D4EDD]/25">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-sm font-semibold text-white">Visual Design Brief</h3>
                  <p className="text-[11px] text-zinc-400 mt-1">Build a consistent image-generation brief from this Character Bible. This prepares prompts; it does not generate images by itself.</p>
                </div>
                <select className="studio-input text-xs" value={visualStyle} onChange={(e) => setVisualStyle(e.target.value)}>
                  <option>Cinematic 3D animation</option>
                  <option>Anime 2D</option>
                  <option>Western TV cartoon</option>
                  <option>Stylized game character</option>
                  <option>Storybook illustration</option>
                </select>
              </div>
              <div className="text-xs text-zinc-300 bg-black/30 rounded-xl p-3 leading-relaxed">
                Create a professional {visualStyle.toLowerCase()} character model sheet for {selected.name}. Character description: {selected.description}. Personality: {selected.personality}. Age category: {selected.age_category}. Hair: {selected.hair_style}, color {selected.hair_color}. Eyes: {selected.eye_color}. Skin tone: {selected.skin_tone}. Outfit: {selected.clothing || selected.outfit_specs}. Accessories: {selected.accessories}. Preserve the exact same face, hairstyle, body proportions, colors, clothing construction and accessories in every view. Show full-body front view, strict side profile and back view in separate aligned panels, plus a clear face close-up and a small expression strip for: {selected.default_expressions}. Neutral studio background, even soft lighting, clean silhouette, readable shapes, production-ready animation reference, no text, no watermark, no extra characters.
              </div>
              <div className="flex justify-end">
                <button
                  onClick={async () => {
                    const prompt = `Create a professional ${visualStyle.toLowerCase()} character model sheet for ${selected.name}. Character description: ${selected.description}. Personality: ${selected.personality}. Age category: ${selected.age_category}. Hair: ${selected.hair_style}, color ${selected.hair_color}. Eyes: ${selected.eye_color}. Skin tone: ${selected.skin_tone}. Outfit: ${selected.clothing || selected.outfit_specs}. Accessories: ${selected.accessories}. Preserve identical face, hairstyle, body proportions, colors, clothing construction and accessories across every view. Show full-body front view, strict side profile and back view in separate aligned panels, a clear face close-up, and expressions: ${selected.default_expressions}. Neutral studio background, even soft lighting, clean silhouette, readable shapes, production-ready animation reference, no text, no watermark, no extra characters.`;
                    await navigator.clipboard.writeText(prompt);
                    setPromptCopied(true);
                    window.setTimeout(() => setPromptCopied(false), 1800);
                  }}
                  className="px-3 py-2 rounded-lg bg-[#9D4EDD] text-white text-xs font-semibold hover:opacity-90"
                >
                  {promptCopied ? 'Copied Design Brief' : 'Copy Design Brief'}
                </button>
              </div>
            </div>

            {/* Editable Character Bible Specs */}
            <div className="studio-panel rounded-2xl p-5 space-y-4">
              <h3 className="text-sm font-semibold text-white">Character Bible Specifications</h3>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Character Name</label>
                  <input className="studio-input w-full" value={editForm.name || ''} onChange={(e) => setEditForm({ ...editForm, name: e.target.value })} />
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Age Category</label>
                  <input className="studio-input w-full" value={editForm.age_category || ''} onChange={(e) => setEditForm({ ...editForm, age_category: e.target.value })} />
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Personality</label>
                  <input className="studio-input w-full" value={editForm.personality || ''} onChange={(e) => setEditForm({ ...editForm, personality: e.target.value })} />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Description</label>
                  <textarea className="studio-input w-full h-16 resize-none" value={editForm.description || ''} onChange={(e) => setEditForm({ ...editForm, description: e.target.value })} />
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Outfit & Clothing Design</label>
                  <textarea className="studio-input w-full h-16 resize-none" value={editForm.clothing || ''} onChange={(e) => setEditForm({ ...editForm, clothing: e.target.value })} />
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-6 gap-3 items-center">
                <div className="col-span-2">
                  <label className="block text-[11px] text-zinc-400 mb-1">Hair Style</label>
                  <input className="studio-input w-full" value={editForm.hair_style || ''} onChange={(e) => setEditForm({ ...editForm, hair_style: e.target.value })} />
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Hair Color</label>
                  <input type="color" className="w-full h-9 rounded bg-transparent cursor-pointer" value={editForm.hair_color || '#2A1F1D'} onChange={(e) => setEditForm({ ...editForm, hair_color: e.target.value })} />
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Eye Color</label>
                  <input type="color" className="w-full h-9 rounded bg-transparent cursor-pointer" value={editForm.eye_color || '#38BDF8'} onChange={(e) => setEditForm({ ...editForm, eye_color: e.target.value })} />
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Skin Tone</label>
                  <input type="color" className="w-full h-9 rounded bg-transparent cursor-pointer" value={editForm.skin_tone || '#F1C7A8'} onChange={(e) => setEditForm({ ...editForm, skin_tone: e.target.value })} />
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Height Scale</label>
                  <input className="studio-input w-full" value={editForm.height_proportions || '1.0'} onChange={(e) => setEditForm({ ...editForm, height_proportions: e.target.value })} />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Accessories</label>
                  <input className="studio-input w-full" value={editForm.accessories || ''} onChange={(e) => setEditForm({ ...editForm, accessories: e.target.value })} />
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Speaking Style</label>
                  <input className="studio-input w-full" value={editForm.speaking_style || ''} onChange={(e) => setEditForm({ ...editForm, speaking_style: e.target.value })} />
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Version Change Note</label>
                  <input className="studio-input w-full" value={changeNote} onChange={(e) => setChangeNote(e.target.value)} />
                </div>
              </div>

              <div className="flex items-center justify-between pt-2">
                <button
                  onClick={async () => {
                    await api.deleteCharacter(selected.character_id);
                    await onRefresh();
                  }}
                  className="text-xs text-rose-400 hover:underline flex items-center gap-1"
                >
                  <Trash2 className="w-3.5 h-3.5" /> Delete Character
                </button>
                <button
                  onClick={() => handleSaveChanges(false)}
                  className="px-4 py-2 rounded-lg bg-[#00F0FF] text-black text-xs font-semibold hover:opacity-90"
                >
                  Save Character Bible
                </button>
              </div>
            </div>

            {/* Version History */}
            <div className="studio-panel rounded-2xl p-4">
              <div className="text-xs font-semibold text-zinc-300 flex items-center gap-1.5 mb-2">
                <History className="w-4 h-4 text-[#9D4EDD]" /> Character Version History
              </div>
              <div className="space-y-1.5 max-h-40 overflow-y-auto">
                {versions.map((v) => (
                  <div key={v.version_id} className="text-xs flex items-center justify-between bg-black/30 rounded-lg px-3 py-2">
                    <span className="text-zinc-200">
                      <b className="text-[#00F0FF]">v{v.version_number}</b> — {v.change_note}
                    </span>
                    <span className="text-[10px] text-zinc-500">{new Date(v.created_at).toLocaleString()}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
