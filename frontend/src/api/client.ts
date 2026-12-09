const API_BASE_URL = (
  (import.meta as ImportMeta & { env?: { VITE_API_BASE_URL?: string } }).env?.VITE_API_BASE_URL ||
  (window.location.hostname.endsWith('.vercel.app') ? 'http://127.0.0.1:8765' : '')
).replace(/\/$/, '');

function resolveApiMedia<T>(value: T): T {
  if (typeof value === 'string' && value.startsWith('/media/')) {
    return `${API_BASE_URL}${value}` as T;
  }
  if (Array.isArray(value)) return value.map(resolveApiMedia) as T;
  if (value && typeof value === 'object') {
    return Object.fromEntries(
      Object.entries(value as Record<string, unknown>).map(([key, item]) => [key, resolveApiMedia(item)])
    ) as T;
  }
  return value;
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${url}`, {
    headers: options?.body instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return resolveApiMedia(await res.json()) as T;
}

export const api = {
  // System & Hardware
  getHealth: () => request<{ status: string; product: string }>('/api/system/health'),
  getHardware: () => request<any>('/api/system/hardware'),
  getCapabilities: () => request<any>('/api/system/capabilities'),

  // Projects, Series, Episodes
  listProjects: () => request<any[]>('/api/projects'),
  createProject: (body: any) => request<any>('/api/projects', { method: 'POST', body: JSON.stringify(body) }),
  getProject: (id: string) => request<any>(`/api/projects/${id}`),
  updateProject: (id: string, body: any) => request<any>(`/api/projects/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
  deleteProject: (id: string) => request<any>(`/api/projects/${id}`, { method: 'DELETE' }),
  backupProject: (id: string) => request<any>(`/api/projects/${id}/backup`, { method: 'POST' }),

  listSeries: () => request<any[]>('/api/series'),
  createSeries: (body: any) => request<any>('/api/series', { method: 'POST', body: JSON.stringify(body) }),
  listEpisodes: (projectId: string) => request<any[]>(`/api/projects/${projectId}/episodes`),
  createEpisode: (projectId: string, body: any) =>
    request<any>(`/api/projects/${projectId}/episodes`, { method: 'POST', body: JSON.stringify(body) }),

  // Styles
  listStyles: () => request<any[]>('/api/styles'),
  createStyle: (body: any) => request<any>('/api/styles', { method: 'POST', body: JSON.stringify(body) }),

  // Characters
  listCharacters: (projectId: string) => request<any[]>(`/api/projects/${projectId}/characters`),
  createCharacter: (projectId: string, body: any) =>
    request<any>(`/api/projects/${projectId}/characters`, { method: 'POST', body: JSON.stringify(body) }),
  updateCharacter: (charId: string, body: any) =>
    request<any>(`/api/characters/${charId}`, { method: 'PATCH', body: JSON.stringify(body) }),
  approveCharacter: (charId: string) => request<any>(`/api/characters/${charId}/approve`, { method: 'POST' }),
  lockCharacter: (charId: string, is_locked: boolean) =>
    request<any>(`/api/characters/${charId}/lock`, { method: 'POST', body: JSON.stringify({ is_locked }) }),
  regenerateCharacterRefs: (charId: string) =>
    request<any>(`/api/characters/${charId}/generate-references`, { method: 'POST' }),
  uploadCharacterRef: (charId: string, slot: string, file: File) => {
    const fd = new FormData();
    fd.append('slot', slot);
    fd.append('file', file);
    return request<any>(`/api/characters/${charId}/upload-reference`, { method: 'POST', body: fd });
  },
  listCharacterVersions: (charId: string) => request<any[]>(`/api/characters/${charId}/versions`),
  deleteCharacter: (charId: string) => request<any>(`/api/characters/${charId}`, { method: 'DELETE' }),

  // Voices
  getVoiceEngines: () => request<any>('/api/voices/engines'),
  listProjectVoices: (projectId: string) => request<any[]>(`/api/projects/${projectId}/voices`),
  upsertCharacterVoice: (charId: string, body: any) =>
    request<any>(`/api/characters/${charId}/voice`, { method: 'PUT', body: JSON.stringify(body) }),
  auditionVoice: (body: any) => request<any>('/api/voices/audition', { method: 'POST', body: JSON.stringify(body) }),

  // Scripts
  listScripts: (projectId: string, episodeId?: string) =>
    request<any[]>(`/api/projects/${projectId}/scripts${episodeId ? `?episode_id=${episodeId}` : ''}`),
  saveScript: (projectId: string, body: any) =>
    request<any>(`/api/projects/${projectId}/scripts`, { method: 'POST', body: JSON.stringify(body) }),
  uploadScript: (projectId: string, file: File, episodeId?: string) => {
    const fd = new FormData();
    fd.append('file', file);
    if (episodeId) fd.append('episode_id', episodeId);
    return request<any>(`/api/projects/${projectId}/scripts/upload`, { method: 'POST', body: fd });
  },
  analyzeScript: (scriptId: string) => request<any>(`/api/scripts/${scriptId}/analyze`, { method: 'POST' }),
  approveScriptScenes: (scriptId: string, body: any) =>
    request<any>(`/api/scripts/${scriptId}/approve-scenes`, { method: 'POST', body: JSON.stringify(body) }),

  // Scenes
  listScenes: (projectId: string, episodeId?: string) =>
    request<any[]>(`/api/projects/${projectId}/scenes${episodeId ? `?episode_id=${episodeId}` : ''}`),
  createScene: (projectId: string, body: any) =>
    request<any>(`/api/projects/${projectId}/scenes`, { method: 'POST', body: JSON.stringify(body) }),
  updateScene: (sceneId: string, body: any) =>
    request<any>(`/api/scenes/${sceneId}`, { method: 'PATCH', body: JSON.stringify(body) }),
  duplicateScene: (sceneId: string) => request<any>(`/api/scenes/${sceneId}/duplicate`, { method: 'POST' }),
  reorderScenes: (projectId: string, scene_ids: string[]) =>
    request<any[]>(`/api/projects/${projectId}/scenes/reorder`, { method: 'POST', body: JSON.stringify({ scene_ids }) }),
  deleteScene: (sceneId: string) => request<any>(`/api/scenes/${sceneId}`, { method: 'DELETE' }),
  generateScene: (sceneId: string, sync = false) =>
    request<any>(`/api/scenes/${sceneId}/generate${sync ? '?sync=true' : ''}`, { method: 'POST' }),
  generateAllScenes: (projectId: string, episodeId?: string) =>
    request<any>(`/api/projects/${projectId}/generate-all${episodeId ? `?episode_id=${episodeId}` : ''}`, { method: 'POST' }),

  // Timeline & Render
  getTimeline: (projectId: string, episodeId?: string) =>
    request<any>(`/api/projects/${projectId}/timeline${episodeId ? `?episode_id=${episodeId}` : ''}`),
  saveTimeline: (projectId: string, body: any) =>
    request<any>(`/api/projects/${projectId}/timeline`, { method: 'PUT', body: JSON.stringify(body) }),

  listJobs: (projectId?: string) => request<any[]>(`/api/jobs${projectId ? `?project_id=${projectId}` : ''}`),
  cancelJob: (jobId: string) => request<any>(`/api/jobs/${jobId}/cancel`, { method: 'POST' }),
  exportProject: (projectId: string, body: any) =>
    request<any>(`/api/projects/${projectId}/export`, { method: 'POST', body: JSON.stringify(body) }),

  // Assets
  listAssets: (projectId?: string) => request<any>(`/api/assets${projectId ? `?project_id=${projectId}` : ''}`),
  uploadAsset: (projectId: string, assetType: string, file: File) => {
    const fd = new FormData();
    fd.append('asset_type', assetType);
    fd.append('file', file);
    return request<any>(`/api/projects/${projectId}/assets/upload`, { method: 'POST', body: fd });
  },
};
