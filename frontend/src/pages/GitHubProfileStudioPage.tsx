import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  ExternalLink,
  Github,
  Image as ImageIcon,
  Lock,
  Palette,
  Plus,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Trash2,
} from 'lucide-react';

interface SocialLink {
  label: string;
  url: string;
}

const THEME_OPTIONS = [
  { id: 'lavender', label: 'Lavender', hex: '#A78BFA' },
  { id: 'teal', label: 'Teal', hex: '#2DD4BF' },
  { id: 'cyan', label: 'Cyan', hex: '#38BDF8' },
  { id: 'emerald', label: 'Emerald', hex: '#34D399' },
  { id: 'rose', label: 'Rose', hex: '#FB7185' },
  { id: 'amber', label: 'Amber', hex: '#FBBF24' },
];

export const GitHubProfileStudioPage: React.FC = () => {
  const [username, setUsername] = useState('crystalclash00-sketch');
  const [displayName, setDisplayName] = useState('');
  const [role, setRole] = useState('AI Animation & Full-Stack Builder');
  const [extraLine, setExtraLine] = useState('MUVORN STUDIO Creator');
  const [tagline, setTagline] = useState('Building local-first creative software and interactive tools.');
  const [phrase1, setPhrase1] = useState('Designing local-first AI tools');
  const [phrase2, setPhrase2] = useState('Animating with code & particles');
  const [phrase3, setPhrase3] = useState('Shipping open-source experiments');
  const [themeColor, setThemeColor] = useState('lavender');
  const [customHex, setCustomHex] = useState('#A78BFA');
  const [links, setLinks] = useState<SocialLink[]>([
    { label: 'GitHub', url: 'https://github.com/crystalclash00-sketch' },
  ]);
  const [enableAction, setEnableAction] = useState(true);
  const [photoFile, setPhotoFile] = useState<File | null>(null);
  const [photoPreviewUrl, setPhotoPreviewUrl] = useState<string>('');

  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [previewTab, setPreviewTab] = useState<'visual' | 'readme' | 'checks' | 'publish'>('visual');

  useEffect(() => {
    fetch('/api/github-profile/history')
      .then((r) => (r.ok ? r.json() : []))
      .then(setHistory)
      .catch(() => {});
  }, []);

  const handlePhotoSelect = (file: File | undefined) => {
    if (!file) return;
    setPhotoFile(file);
    setPhotoPreviewUrl(URL.createObjectURL(file));
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!username.trim()) {
      setError('GitHub username is required.');
      return;
    }
    setGenerating(true);
    setError('');
    try {
      const fd = new FormData();
      fd.append('username', username.trim());
      fd.append('display_name', displayName.trim() || username.trim());
      fd.append('role', role.trim());
      fd.append('extra_line', extraLine.trim());
      fd.append('tagline', tagline.trim());
      fd.append('phrases_json', JSON.stringify([phrase1, phrase2, phrase3].filter((p) => p.trim())));
      fd.append('theme_color', themeColor === 'custom' ? customHex : themeColor);
      fd.append('links_json', JSON.stringify(links.filter((l) => l.label.trim() && l.url.trim())));
      fd.append('enable_daily_action', String(enableAction));
      if (photoFile) {
        fd.append('photo', photoFile);
      } else if (result?.bundle_id) {
        fd.append('reuse_bundle_id', result.bundle_id);
      }

      const res = await fetch('/api/github-profile/generate', { method: 'POST', body: fd });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Generation failed');
      }
      setResult(data);
      fetch('/api/github-profile/history')
        .then((r) => (r.ok ? r.json() : []))
        .then(setHistory)
        .catch(() => {});
    } catch (err: any) {
      setError(err.message || 'Failed to generate GitHub profile');
    } finally {
      setGenerating(false);
    }
  };

  const loadBundle = async (bundleId: string) => {
    const res = await fetch(`/api/github-profile/${bundleId}`);
    if (res.ok) {
      setResult(await res.json());
    }
  };

  const bust = result?.bundle_id || '';

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <Github className="w-5 h-5 text-[#00F0FF]" /> GitHub Profile Studio
          </h1>
          <p className="text-xs text-zinc-400">
            Turn a local portrait photo &amp; real public GitHub API data into animated 1000px GitHub README SVGs. Local preview only — never publishes without you.
          </p>
        </div>
        <div className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-[11px] text-emerald-300">
          <Lock className="w-3.5 h-3.5" /> Raw photo stays local • Never auto-pushed
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left Form */}
        <form onSubmit={handleGenerate} className="lg:col-span-5 studio-panel rounded-2xl p-5 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">GitHub Username *</label>
              <input
                className="studio-input w-full"
                placeholder="e.g., crystalclash00-sketch"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
              />
            </div>
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Display Name</label>
              <input
                className="studio-input w-full"
                placeholder="Your display name"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Role Line</label>
              <input className="studio-input w-full" value={role} onChange={(e) => setRole(e.target.value)} />
            </div>
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">School / Company / Extra Line</label>
              <input className="studio-input w-full" value={extraLine} onChange={(e) => setExtraLine(e.target.value)} />
            </div>
          </div>

          <div>
            <label className="block text-[11px] text-zinc-400 mb-1">Tagline</label>
            <input className="studio-input w-full" value={tagline} onChange={(e) => setTagline(e.target.value)} />
          </div>

          <div>
            <label className="block text-[11px] text-zinc-400 mb-1">3 Rotating Intro Phrases</label>
            <div className="space-y-1.5">
              <input className="studio-input w-full text-xs" value={phrase1} onChange={(e) => setPhrase1(e.target.value)} placeholder="Phrase 1" />
              <input className="studio-input w-full text-xs" value={phrase2} onChange={(e) => setPhrase2(e.target.value)} placeholder="Phrase 2" />
              <input className="studio-input w-full text-xs" value={phrase3} onChange={(e) => setPhrase3(e.target.value)} placeholder="Phrase 3" />
            </div>
          </div>

          {/* Theme Colour */}
          <div>
            <label className="block text-[11px] text-zinc-400 mb-1.5 flex items-center gap-1">
              <Palette className="w-3.5 h-3.5 text-[#9D4EDD]" /> Theme Colour
            </label>
            <div className="flex flex-wrap gap-2 items-center">
              {THEME_OPTIONS.map((opt) => (
                <button
                  type="button"
                  key={opt.id}
                  onClick={() => setThemeColor(opt.id)}
                  className={`px-2.5 py-1 rounded-lg text-xs border flex items-center gap-1.5 ${
                    themeColor === opt.id ? 'border-[#00F0FF] bg-white/10 text-white' : 'border-white/10 text-zinc-400'
                  }`}
                >
                  <span className="w-3 h-3 rounded-full" style={{ backgroundColor: opt.hex }} />
                  {opt.label}
                </button>
              ))}
              <label className="flex items-center gap-1.5 text-xs text-zinc-400 cursor-pointer">
                <input
                  type="color"
                  value={customHex}
                  onChange={(e) => {
                    setCustomHex(e.target.value);
                    setThemeColor('custom');
                  }}
                  className="w-7 h-7 bg-transparent cursor-pointer"
                />
                Custom
              </label>
            </div>
          </div>

          {/* Portrait Upload */}
          <div className="bg-black/35 border border-white/10 rounded-xl p-3 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-white flex items-center gap-1.5">
                <ImageIcon className="w-4 h-4 text-[#00F0FF]" /> Local Portrait Photo
              </span>
              <span className="text-[10px] text-zinc-500">Head &amp; shoulders, plain background best</span>
            </div>
            <div className="flex items-center gap-3">
              {photoPreviewUrl ? (
                <img src={photoPreviewUrl} alt="Portrait preview" className="w-14 h-14 rounded-lg object-cover border border-white/20" />
              ) : (
                <div className="w-14 h-14 rounded-lg bg-zinc-900 border border-dashed border-white/15 flex items-center justify-center text-[10px] text-zinc-500">
                  Optional
                </div>
              )}
              <label className="cursor-pointer px-3 py-1.5 rounded-lg bg-white/5 border border-white/10 text-xs text-zinc-200 hover:bg-white/10">
                Choose Local Photo...
                <input type="file" accept="image/*" className="hidden" onChange={(e) => handlePhotoSelect(e.target.files?.[0])} />
              </label>
              {photoFile && (
                <span className="text-[11px] text-zinc-400 truncate max-w-[140px]">{photoFile.name}</span>
              )}
            </div>
          </div>

          {/* Social Links */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <label className="text-[11px] text-zinc-400">Social Link Badges</label>
              <button
                type="button"
                onClick={() => setLinks([...links, { label: '', url: '' }])}
                className="text-[11px] text-[#00F0FF] flex items-center gap-1 hover:underline"
              >
                <Plus className="w-3 h-3" /> Add Link
              </button>
            </div>
            {links.map((lk, idx) => (
              <div key={idx} className="flex gap-2 items-center">
                <input
                  className="studio-input w-28 text-xs"
                  placeholder="Label"
                  value={lk.label}
                  onChange={(e) => {
                    const next = [...links];
                    next[idx] = { ...next[idx], label: e.target.value };
                    setLinks(next);
                  }}
                />
                <input
                  className="studio-input flex-1 text-xs"
                  placeholder="https://..."
                  value={lk.url}
                  onChange={(e) => {
                    const next = [...links];
                    next[idx] = { ...next[idx], url: e.target.value };
                    setLinks(next);
                  }}
                />
                <button
                  type="button"
                  onClick={() => setLinks(links.filter((_, i) => i !== idx))}
                  className="p-1 text-zinc-500 hover:text-rose-400"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>

          <label className="flex items-center gap-2 text-xs text-zinc-300 cursor-pointer">
            <input
              type="checkbox"
              checked={enableAction}
              onChange={(e) => setEnableAction(e.target.checked)}
              className="accent-[#00F0FF]"
            />
            Include optional daily GitHub Actions workflow (.github/workflows/update-stats.yml)
          </label>

          {error && (
            <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-500/40 text-xs text-rose-200">{error}</div>
          )}

          <button
            type="submit"
            disabled={generating}
            className="w-full py-2.5 rounded-xl bg-gradient-to-r from-[#00F0FF] to-[#9D4EDD] text-black font-semibold text-sm flex items-center justify-center gap-2 hover:opacity-90 disabled:opacity-50"
          >
            {generating ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            {generating ? 'Fetching GitHub Data & Building SVGs...' : 'Generate Local Profile Preview'}
          </button>

          {history.length > 0 && (
            <div className="pt-2 border-t border-white/10">
              <div className="text-[11px] text-zinc-500 mb-1.5">Recent Local Builds</div>
              <div className="flex flex-wrap gap-1.5">
                {history.slice(0, 5).map((h) => (
                  <button
                    type="button"
                    key={h.bundle_id}
                    onClick={() => loadBundle(h.bundle_id)}
                    className="px-2.5 py-1 rounded-lg bg-white/5 border border-white/10 text-[11px] text-zinc-300 hover:border-[#00F0FF]"
                  >
                    @{h.username}
                  </button>
                ))}
              </div>
            </div>
          )}
        </form>

        {/* Right Live Preview */}
        <div className="lg:col-span-7 studio-panel rounded-2xl p-5 flex flex-col space-y-4">
          {!result ? (
            <div className="flex-1 flex flex-col items-center justify-center text-center p-10 border border-dashed border-white/10 rounded-xl space-y-2">
              <Github className="w-10 h-10 text-zinc-600" />
              <div className="text-sm font-medium text-zinc-300">No Local Profile Preview Generated Yet</div>
              <p className="text-xs text-zinc-500 max-w-md">
                Enter your GitHub username, optional local portrait photo, and theme colour on the left, then click{' '}
                <b>Generate Local Profile Preview</b>.
              </p>
            </div>
          ) : (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex bg-[#0e0e13] p-1 rounded-xl border border-white/10">
                  {[
                    { id: 'visual', label: 'Visual SVG Preview' },
                    { id: 'readme', label: 'README.md' },
                    { id: 'checks', label: 'Validation' },
                    { id: 'publish', label: 'Publish Guide' },
                  ].map((t) => (
                    <button
                      key={t.id}
                      onClick={() => setPreviewTab(t.id as any)}
                      className={`px-3 py-1 rounded-lg text-xs font-medium ${
                        previewTab === t.id ? 'bg-[#00F0FF] text-black font-semibold' : 'text-zinc-400 hover:text-white'
                      }`}
                    >
                      {t.label}
                    </button>
                  ))}
                </div>

                <a
                  href={result.download_url}
                  download
                  className="px-3.5 py-1.5 rounded-lg bg-emerald-500 text-black text-xs font-semibold flex items-center gap-1.5 hover:opacity-90"
                >
                  <Download className="w-3.5 h-3.5" /> Download Bundle ZIP
                </a>
              </div>

              {/* Honest API / Portrait capability notices */}
              {(result.github_data?.notes || []).map((n: string, i: number) => (
                <div key={i} className="p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-[11px] text-amber-200 flex items-start gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                  <span>{n}</span>
                </div>
              ))}

              {previewTab === 'visual' && (
                <div className="space-y-3 max-h-[700px] overflow-y-auto pr-1">
                  <div className="text-[11px] text-zinc-400 flex items-center justify-between">
                    <span>
                      Hero dots: <b className="text-[#00F0FF]">{result.portrait_meta?.intro_dot_count}</b> • Portrait source:{' '}
                      <b>{result.portrait_meta?.portrait_source}</b>
                    </span>
                    <button
                      type="button"
                      onClick={() => loadBundle(result.bundle_id)}
                      className="text-[#00F0FF] hover:underline flex items-center gap-1"
                    >
                      <RefreshCw className="w-3 h-3" /> Replay SVG Animations
                    </button>
                  </div>
                  <img src={`${result.assets['hero.svg']}?r=${bust}`} alt="Hero SVG" className="w-full rounded-xl border border-white/10" />
                  <img src={`${result.assets['divider.svg']}?r=${bust}`} alt="Divider SVG" className="w-full" />
                  <img src={`${result.assets['about.svg']}?r=${bust}`} alt="About SVG" className="w-full rounded-xl border border-white/10" />
                  <img src={`${result.assets['divider.svg']}?r=${bust}`} alt="Divider SVG" className="w-full" />
                  <img src={`${result.assets['stats.svg']}?r=${bust}`} alt="Stats SVG" className="w-full rounded-xl border border-white/10" />
                  <img src={`${result.assets['footer.svg']}?r=${bust}`} alt="Footer SVG" className="w-full rounded-xl border border-white/10" />
                </div>
              )}

              {previewTab === 'readme' && (
                <pre className="p-4 rounded-xl bg-black/50 border border-white/10 text-xs text-zinc-200 overflow-x-auto max-h-[600px]">
                  {result.readme_markdown}
                </pre>
              )}

              {previewTab === 'checks' && (
                <div className="space-y-2 max-h-[600px] overflow-y-auto">
                  <div className={`p-3 rounded-xl border text-xs font-semibold flex items-center gap-2 ${
                    result.validation?.passed
                      ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300'
                      : 'bg-rose-500/15 border-rose-500/40 text-rose-300'
                  }`}>
                    <ShieldCheck className="w-4 h-4" />
                    {result.validation?.passed ? 'All Automated SVG & README Checks Passed' : 'Some Checks Failed'}
                  </div>
                  {(result.validation?.checks || []).map((c: any, idx: number) => (
                    <div key={idx} className="flex items-center justify-between bg-black/35 rounded-lg px-3 py-2 text-xs border border-white/5">
                      <span className="text-zinc-200 flex items-center gap-2">
                        <CheckCircle2 className={`w-3.5 h-3.5 ${c.passed ? 'text-emerald-400' : 'text-rose-400'}`} />
                        {c.name}
                      </span>
                      <span className="text-zinc-400 font-mono text-[11px]">{c.detail}</span>
                    </div>
                  ))}
                </div>
              )}

              {previewTab === 'publish' && (
                <div className="space-y-3 text-xs text-zinc-300 bg-black/35 rounded-xl p-4 border border-white/10">
                  <div className="font-semibold text-white">Manual Publish Steps (When Ready)</div>
                  <ol className="list-decimal list-inside space-y-1.5 text-zinc-400">
                    <li>Download the Bundle ZIP above and extract it into an empty folder (your raw portrait photo is NOT included).</li>
                    <li>
                      Create a <b>public</b> GitHub repository named exactly <code className="text-[#00F0FF]">{result.config.username}/{result.config.username}</code>.
                    </li>
                    <li>Push the extracted folder manually:</li>
                  </ol>
                  <pre className="p-3 rounded-lg bg-black/60 border border-white/10 font-mono text-[11px] text-[#00F0FF] overflow-x-auto">
{`git init && git add -A && git commit -m "Profile makeover"
git branch -M main
git remote add origin https://github.com/${result.config.username}/${result.config.username}.git
git push -u origin main`}
                  </pre>
                  {enableAction && (
                    <p className="text-zinc-400">
                      To enable the daily stats refresh, open <b>Settings → Actions → General → Workflow permissions</b> and choose <b>Read and write</b>, then run the workflow once from the Actions tab.
                    </p>
                  )}
                  <a
                    href={`https://github.com/${result.config.username}`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-[#00F0FF] hover:underline"
                  >
                    Open github.com/{result.config.username} <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};
