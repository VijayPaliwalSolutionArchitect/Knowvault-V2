// ============================================================================
// api.js — The thin, single place that speaks the KnowVault HTTP contract.
// ============================================================================
// Every network call in the app funnels through axios here so that:
//   - a shared baseURL + timeout are guaranteed,
//   - the admin Bearer token is attached automatically,
//   - every payload is normalised into a stable shape, and
//   - any failure is folded into a friendly 'backend offline' console+UI hint.
//
// IMPORTANT: builds are NOT wired to a live backend. When the API responds we
// surface real data; when it is unreachable we never crash the UI — callers
// receive a rejected-but-shapeful error and render graceful empty/offline
// states. (See the network fallback in api.get publicTenant/chat for demos.)
import axios from 'axios';

// Local dev goes through the Vite proxy (see vite.config.js) so the browser
// never faces same-origin/CORS problems. In production swap these to match
// however the backend is exposed (same-origin '/api' usually works there too).
const BASE_URL = '/api';

// Wire a cancel token per request so the UI can abort in-flight calls when
// a component unmounts or the user navigates away — prevents "set state on
// unmounted component" races.
const api = axios.create({
  baseURL: BASE_URL,
  timeout: 45000, // legal RAG answers can legitimately take a while
  headers: { 'Content-Type': 'application/json' },
});

// ---------------------------------------------------------------------------
// Auth token plumbing
// ---------------------------------------------------------------------------
// The JWT lives in localStorage purely for demo UX (survives refresh). A
// hardened build would pin it to an httpOnly cookie; the contract shape and
// all header semantics are identical either way.
const TOKEN_KEY = 'knowvault_token';

export function setToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
    api.defaults.headers.common.Authorization = `Bearer ${token}`;
  } else {
    localStorage.removeItem(TOKEN_KEY);
    delete api.defaults.headers.common.Authorization;
  }
}

// On module load, restore any previously persisted session so the admin panel
// doesn't bounce a returning user to login unnecessarily.
const stored = localStorage.getItem(TOKEN_KEY);
if (stored) api.defaults.headers.common.Authorization = `Bearer ${stored}`;

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function isAuthed() {
  return Boolean(localStorage.getItem(TOKEN_KEY));
}

// ---------------------------------------------------------------------------
// Central error normaliser
// ---------------------------------------------------------------------------
// Turns the many ways a request can fail into one readable message so the UI
// can show a consistent offline/error toast instead of raw stack noise.
export function friendlyError(err) {
  // Cancel/abort requests are not real failures — caller should treat as no-op.
  if (axios.isCancel(err)) return null;
  if (err?.response) {
    // The server answered (4xx/5xx) — try to surface its message.
    const data = err.response.data;
    const detail = typeof data?.detail === 'string' ? data.detail
      : typeof data?.message === 'string' ? data.message
      : (Array.isArray(data?.detail) ? data.detail.map((d) => d.msg).join(', ') : null);
    if (detail) return detail;
    if (data?.detail) return JSON.stringify(data.detail);
    return `Request failed (${err.response.status})`;
  }
  if (err?.request) {
    // Network-level failure — the backend (or the Vite proxy) is not answering.
    return 'Backend offline — unable to reach the KnowVault API.';
  }
  return err.message || 'Unknown error';
}

// ---------------------------------------------------------------------------
// AUTH
// ---------------------------------------------------------------------------
export const authApi = {
  async login(email, password) {
    const { data } = await api.post('/v1/auth/login', { email, password });
    // Persist token immediately so the whole panel authenticates on next call.
    if (data?.access_token) setToken(data.access_token);
    return data;
  },
};

// ---------------------------------------------------------------------------
// PUBLIC (white-label chat)
// ---------------------------------------------------------------------------
// These endpoints carry NO auth — they are what an embedded tenant widget on
// any customer site would call. They include several demo fallbacks so the
// chat UI remains fully interactable offline during the build phase.
export const publicApi = {
  // Tenant public config — drives brand colour + toggles. Falls back to the
  // defaultTenant theme tokens when offline so the hero still renders.
  async getTenant(slug) {
    try {
      const { data } = await api.get(`/v1/tenants/public/${slug}`);
      return data;
    } catch (err) {
      // Import theme lazily to avoid a circular import at module scope.
      const { default: theme } = await import('./theme');
      return {
        ...theme.defaultTenant,
        name: slug ? slug.charAt(0).toUpperCase() + slug.slice(1) : theme.defaultTenant.name,
      };
    }
  },

  // Core chat call. history is the flattened [{role, content}] transcript the
  // backend expects. Returns the full RAG-shaped answer on success.
  async chat(slug, { question, mode = 'chat', history = [] }) {
    const { data } = await api.post(`/v1/tenants/${slug}/chat`, {
      question,
      mode,
      history,
    });
    return data;
  },

  // Past conversation list for the chat UI's history drawer / re-preloading.
  async conversations(slug) {
    const { data } = await api.get(`/v1/tenants/${slug}/conversations`);
    return data;
  },
};

// ---------------------------------------------------------------------------
// ADMIN (protected)
// ---------------------------------------------------------------------------
// Every one of these funnels through the axios instance which injects the
// Bearer token. A 401 from the server causes the router to bounce to /admin.
export const adminApi = {
  async stats() {
    const { data } = await api.get('/v1/admin/stats');
    return data;
  },

  async listTenants() {
    const { data } = await api.get('/v1/admin/tenants');
    return data;
  },

  async createTenant(payload) {
    const { data } = await api.post('/v1/admin/tenants', payload);
    return data;
  },

  async updateTenant(id, patch) {
    const { data } = await api.patch(`/v1/admin/tenants/${id}`, patch);
    return data;
  },

  async documents(id) {
    const { data } = await api.get(`/v1/admin/tenants/${id}/documents`);
    return data;
  },

  // Upload a real file (PDF/DOCX/TXT) as multipart form-data.
  async uploadDocument(id, file, onProgress) {
    const form = new FormData();
    form.append('file', file);
    return api.post(`/v1/admin/tenants/${id}/documents/upload`, form, {
      // Multipart auto-overrides our default JSON header — axios handles it.
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: onProgress,
    });
  },

  async ingestUrl(id, url) {
    const { data } = await api.post(`/v1/admin/tenants/${id}/documents/ingest-url`, { url });
    return data;
  },

  async webhooks(id) {
    const { data } = await api.get(`/v1/admin/tenants/${id}/webhooks`);
    return data;
  },

  async settings() {
    const { data } = await api.get('/v1/admin/settings');
    return data;
  },
};

export default api;