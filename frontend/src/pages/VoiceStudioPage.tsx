import React, { useEffect, useState } from 'react';
import { Check, Mic, Play, Save, Volume2 } from 'lucide-react';
import { Character, Project, VoiceProfile } from '../types/studio';
import { api } from '../api/client';

interface Props {
  project: Project | null;
  characters: Character[];
  onRefresh: () => Promise<void>;
}

const EMOTIONS = ['calm', 'happy', 'sad', 'excited', 'serious', 'angry', 'mysterious', 'narration'];
const LANGUAGES = ['English', 'Bangla', 'Banglish'];

export const VoiceStudioPage: React.FC<Props> = ({ project, characters, onRefresh }) => {
  const [engines, setEngines] = useState<any>(null);
  const [selectedCharId, setSelectedCharId] = useState<string>('');
  const [backend, setBackend] = useState('sapi5');
  const [modelName, setModelName] = useState('tts-1');
  const [voiceType, setVoiceType] = useState('Microsoft David Desktop');
  const [pitch, setPitch] = useState(1.0);
  const [speed, setSpeed] = useState(1.0);
  const [emotion, setEmotion] = useState('calm');
  const [speakingStyle, setSpeakingStyle] = useState('Natural');
  const [language, setLanguage] = useState('English');
  const [pronunciationText, setPronunciationText] = useState('');
  const [auditionText, setAuditionText] = useState('What is this? I think someone left this mysterious letter here.');
  const [auditionAudioUrl, setAuditionAudioUrl] = useState('');
  const [auditionNote, setAuditionNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');

  useEffect(() => {
    api.getVoiceEngines().then(setEngines).catch(() => {});
  }, []);

  useEffect(() => {
    if (characters.length > 0 && !characters.some((c) => c.character_id === selectedCharId)) {
      setSelectedCharId(characters[0].character_id);
    }
  }, [characters]);

  useEffect(() => {
    const ch = characters.find((c) => c.character_id === selectedCharId);
    const vp: VoiceProfile | null | undefined = ch?.voice_profile;
    if (vp) {
      setBackend(vp.backend || 'sapi5');
      setVoiceType(vp.voice_type || 'Microsoft David Desktop');
      setModelName(vp.model_name || 'tts-1');
      setPitch(vp.pitch ?? 1.0);
      setSpeed(vp.speed ?? 1.0);
      setEmotion(vp.emotion || 'calm');
      setSpeakingStyle(vp.speaking_style || 'Natural');
      setLanguage(vp.language || 'English');
      const entries = Object.entries(vp.pronunciation || {}).map(([k, v]) => `${k}=${v}`);
      setPronunciationText(entries.join('\n'));
    }
  }, [selectedCharId, characters]);

  const parsePronunciation = (): Record<string, string> => {
    const map: Record<string, string> = {};
    for (const line of pronunciationText.split('\n')) {
      const idx = line.indexOf('=');
      if (idx > 0) {
        map[line.slice(0, idx).trim()] = line.slice(idx + 1).trim();
      }
    }
    return map;
  };

  const handleAudition = async () => {
    setBusy(true);
    setAuditionNote('');
    try {
      const res = await api.auditionVoice({
        project_id: project?.project_id,
        character_id: selectedCharId || null,
        text: auditionText,
        backend,
        model_name: modelName,
        voice_type: voiceType,
        pitch,
        speed,
        emotion,
        language,
        pronunciation: parsePronunciation(),
      });
      setAuditionAudioUrl(`${res.media_url}?t=${Date.now()}`);
      setAuditionNote(res.note || `Synthesized locally via ${res.backend_used} (${res.duration}s)`);
    } finally {
      setBusy(false);
    }
  };

  const handleSave = async () => {
    if (!selectedCharId) return;
    await api.upsertCharacterVoice(selectedCharId, {
      voice_type: voiceType,
      backend,
      model_name: modelName,
      pitch,
      speed,
      emotion,
      speaking_style: speakingStyle,
      language,
      pronunciation: parsePronunciation(),
    });
    await onRefresh();
    setSavedMsg('Voice profile locked to character across episodes!');
    setTimeout(() => setSavedMsg(''), 3000);
  };

  const sapiVoices: any[] = engines?.sapi_voices || [];
  const piperModels: any[] = engines?.piper_models || [];
  const kokoroModels: any[] = engines?.kokoro_models || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-white">Voice Studio</h1>
        <p className="text-xs text-zinc-400">
          Assign consistent local voices, emotional delivery, pitch/speed, and pronunciation rules per character. No paid APIs required.
        </p>
      </div>

      {/* Installed Local TTS Engines */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {(engines?.backends || []).map((b: any) => (
          <div key={b.id} className="studio-panel rounded-xl p-4">
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold text-white">{b.name}</span>
              <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                b.ready ? 'bg-emerald-500/20 text-emerald-300' : 'bg-amber-500/20 text-amber-300'
              }`}>
                {b.ready ? 'Ready Offline' : 'Needs Voice Model'}
              </span>
            </div>
            <div className="text-[11px] text-zinc-400 mt-1">License: {b.license}</div>
            {b.note && <div className="text-[11px] text-zinc-500 mt-1">{b.note}</div>}
          </div>
        ))}
      </div>

      {!project ? (
        <div className="studio-panel rounded-xl p-6 text-center text-sm text-zinc-400">
          Select a project to assign character voice profiles. You can still test voice audition below.
        </div>
      ) : null}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Character List */}
        {project && (
          <div className="lg:col-span-4 space-y-2">
            <div className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-2">Project Cast</div>
            {characters.length === 0 ? (
              <div className="studio-panel rounded-xl p-4 text-xs text-zinc-400">
                Create characters in Character Studio first to assign voice profiles.
              </div>
            ) : (
              characters.map((ch) => (
                <button
                  key={ch.character_id}
                  onClick={() => setSelectedCharId(ch.character_id)}
                  className={`w-full p-3 rounded-xl border text-left transition ${
                    selectedCharId === ch.character_id
                      ? 'border-[#00F0FF] bg-[#00F0FF]/10'
                      : 'border-white/10 bg-[#111115] hover:border-white/25'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold text-white">{ch.name}</span>
                    <span className="text-[10px] text-[#00F0FF]">{ch.voice_profile?.backend || 'sapi5'}</span>
                  </div>
                  <div className="text-[11px] text-zinc-400 mt-0.5 truncate">
                    {ch.voice_profile?.voice_type || 'Default'} • {ch.voice_profile?.emotion || 'calm'} • {ch.voice_profile?.language || 'English'}
                  </div>
                </button>
              ))
            )}
          </div>
        )}

        {/* Voice Config & Audition */}
        <div className={project ? 'lg:col-span-8 space-y-4' : 'lg:col-span-12 space-y-4'}>
          <div className="studio-panel rounded-2xl p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-white flex items-center gap-2">
                <Mic className="w-4 h-4 text-[#00F0FF]" /> Voice Profile Configuration
              </h2>
              {savedMsg && (
                <span className="text-xs text-emerald-400 flex items-center gap-1">
                  <Check className="w-3.5 h-3.5" /> {savedMsg}
                </span>
              )}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">TTS Backend</label>
                <select className="studio-input w-full" value={backend} onChange={(e) => setBackend(e.target.value)}>
                  <option value="sapi5">Windows SAPI5 (Offline Built-in)</option>
                  <option value="piper">Piper Neural ONNX {piperModels.length ? `(${piperModels.length})` : '(Needs .onnx)'}</option>
                  <option value="kokoro">Kokoro-82M ONNX {kokoroModels.length ? `(${kokoroModels.length})` : '(Needs .onnx)'}</option>
                  <option value="voicestudio">VoiceStudio (local, open-source app)</option>
                </select>
              </div>
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">Voice / Model</label>
                {backend === 'voicestudio' && (engines?.voicestudio?.voices || []).length > 0 ? (
                  <select className="studio-input w-full" value={voiceType} onChange={(e) => setVoiceType(e.target.value)}>
                    {(engines.voicestudio.voices as any[]).map((v: any, i: number) => {
                      const id = v.voice_id || v.id || v.name || 'default';
                      return <option key={id + i} value={id}>{v.name || id}</option>;
                    })}
                  </select>
                ) : backend === 'sapi5' && sapiVoices.length > 0 ? (
                  <select className="studio-input w-full" value={voiceType} onChange={(e) => setVoiceType(e.target.value)}>
                    {sapiVoices.map((v) => (
                      <option key={v.name} value={v.name}>{v.name} ({v.gender})</option>
                    ))}
                  </select>
                ) : (
                  <input className="studio-input w-full" value={voiceType} onChange={(e) => setVoiceType(e.target.value)} />
                )}
              </div>
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">Language</label>
                <select className="studio-input w-full" value={language} onChange={(e) => setLanguage(e.target.value)}>
                  {LANGUAGES.map((l) => <option key={l} value={l}>{l}</option>)}
                </select>
              </div>
            </div>

            {backend === 'voicestudio' && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 rounded-xl border border-[#9D4EDD]/30 bg-[#9D4EDD]/5 p-3">
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">VoiceStudio Engine ID</label>
                  <input className="studio-input w-full" value={modelName} onChange={(e) => setModelName(e.target.value)} placeholder="tts-1 or installed engine id" />
                </div>
                <div className="text-[11px] text-zinc-400 self-end">
                  {engines?.voicestudio?.ready ? 'Connected. VoiceStudio must remain open on this PC.' : 'Not connected. Start VoiceStudio locally at http://127.0.0.1:3900.'}
                  <div className="text-zinc-500 mt-1">Model downloads and model licences are managed separately by VoiceStudio.</div>
                </div>
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <div className="flex justify-between text-[11px] text-zinc-400 mb-1">
                  <span>Pitch</span><span className="text-[#00F0FF]">{pitch.toFixed(2)}×</span>
                </div>
                <input type="range" min="0.7" max="1.4" step="0.02" value={pitch} onChange={(e) => setPitch(Number(e.target.value))} className="w-full accent-[#00F0FF]" />
              </div>
              <div>
                <div className="flex justify-between text-[11px] text-zinc-400 mb-1">
                  <span>Speaking Speed</span><span className="text-[#9D4EDD]">{speed.toFixed(2)}×</span>
                </div>
                <input type="range" min="0.7" max="1.4" step="0.02" value={speed} onChange={(e) => setSpeed(Number(e.target.value))} className="w-full accent-[#9D4EDD]" />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">Default Emotion</label>
                <select className="studio-input w-full" value={emotion} onChange={(e) => setEmotion(e.target.value)}>
                  {EMOTIONS.map((em) => <option key={em} value={em}>{em.charAt(0).toUpperCase() + em.slice(1)}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">Speaking Style Notes</label>
                <input className="studio-input w-full" value={speakingStyle} onChange={(e) => setSpeakingStyle(e.target.value)} />
              </div>
            </div>

            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Pronunciation Overrides (word=phonetic, one per line)</label>
              <textarea
                className="studio-input w-full h-16 font-mono text-xs"
                placeholder="Muvorn=Moo-vorn"
                value={pronunciationText}
                onChange={(e) => setPronunciationText(e.target.value)}
              />
            </div>

            {selectedCharId && (
              <div className="flex justify-end">
                <button
                  onClick={handleSave}
                  className="px-4 py-2 rounded-lg bg-[#00F0FF] text-black text-xs font-semibold flex items-center gap-1.5 hover:opacity-90"
                >
                  <Save className="w-3.5 h-3.5" /> Save Voice Profile to Character
                </button>
              </div>
            )}
          </div>

          {/* Audition Box */}
          <div className="studio-panel rounded-2xl p-5 space-y-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Volume2 className="w-4 h-4 text-[#9D4EDD]" /> Audition Voice Locally
            </h3>
            <textarea
              className="studio-input w-full h-20"
              value={auditionText}
              onChange={(e) => setAuditionText(e.target.value)}
            />
            <div className="flex flex-wrap items-center justify-between gap-3">
              <button
                onClick={handleAudition}
                disabled={busy}
                className="px-4 py-2 rounded-lg bg-[#9D4EDD] text-white text-xs font-semibold flex items-center gap-1.5 hover:opacity-90 disabled:opacity-50"
              >
                <Play className="w-3.5 h-3.5" /> {busy ? 'Synthesizing...' : 'Generate & Audition'}
              </button>
              {auditionNote && <span className="text-xs text-zinc-400">{auditionNote}</span>}
            </div>
            {auditionAudioUrl && (
              <audio controls src={auditionAudioUrl} className="w-full mt-2" autoPlay />
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
