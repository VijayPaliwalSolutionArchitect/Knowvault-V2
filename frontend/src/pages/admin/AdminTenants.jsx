// ============================================================================
// AdminTenants.jsx — Multi-tenant management: list, create, inline edit.
// ============================================================================
// Supports:
//   • list all tenants (GET /admin/tenants)
//   • create new tenant (POST /admin/tenants) — with brand color, llm overrides,
//     legal_mode, citation_forced, site_sources
//   • inline edit of a tenant's editable fields (PATCH /admin/tenants/:id)
//   • per-tenant documents link (routes to /admin/tenants/:id/documents)
// Edits are staged in local state and flushed to the API on "Save".
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { adminApi } from '../../api';
import { toast } from '../../components/ui/ToastHost';
import PageHeader from '../../components/admin/PageHeader';

// Fields surfaced for create/edit — what the backend contract documents.
const EMPTY_FORM = {
  name: '',
  slug: '',
  brand_color: '#7c3aed',
  llm_provider: 'local',
  llm_model: '',
  legal_mode: false,
  citation_forced: false,
  voice_enabled: true,
  site_sources: '',
  primary_lang: 'en',
};

export default function AdminTenants() {
  const [tenants, setTenants] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showCreate, setShowCreate] = useState(false);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  // Which tenant id is currently being edited inline.
  const [editingId, setEditingId] = useState(null);
  // Per-id edited draft values.
  const [draft, setDraft] = useState({});
  const [savingId, setSavingId] = useState(null);

  const load = () => {
    setLoading(true);
    adminApi
      .listTenants()
      .then((rows) => setTenants(rows))
      .catch(() => setError('Failed to load tenants — backend offline.'))
      .finally(() => setLoading(false));
  };
  useEffect(load, []);

  // ---- Create ------------------------------------------------------------
  const submitCreate = async (e) => {
    e.preventDefault();
    if (creating) return;
    setCreating(true);
    try {
      // Convert the optional site_sources textarea into an array.
      const siteSources = form.site_sources
        ? form.site_sources.split(',').map((s) => s.trim()).filter(Boolean)
        : [];
      const created = await adminApi.createTenant({
        ...form,
        site_sources: siteSources,
        voice_enabled: form.voice_enabled,
      });
      setTenants((cur) => [...cur, created]);
      setShowCreate(false);
      setForm(EMPTY_FORM);
      toast('success', `Tenant "${created.name}" created`);
    } catch (err) {
      toast('error', err?.response?.data?.detail || 'Failed to create tenant');
    } finally {
      setCreating(false);
    }
  };

  // ---- Inline edit -------------------------------------------------------
  const beginEdit = (t) => {
    setEditingId(t.id);
    setDraft((cur) => ({ ...cur, [t.id]: { ...t } }));
  };

  const updateDraft = (id, patch) =>
    setDraft((cur) => ({ ...cur, [id]: { ...cur[id], ...patch } }));

  const saveEdit = async (t) => {
    const { [t.id]: cur, ...rest } = draft;
    const changed = cur;
    if (!changed) return;
    setSavingId(t.id);
    try {
      const updated = await adminApi.updateTenant(t.id, changed);
      setTenants((rows) => rows.map((r) => (r.id === t.id ? { ...r, ...updated } : r)));
      setEditingId(null);
      toast('success', `Tenant "${updated.name || t.name}" updated`);
    } catch (err) {
      toast('error', err?.response?.data?.detail || 'Failed to update tenant');
    } finally {
      setSavingId(null);
    }
  };

  return (
    <div>
      <PageHeader
        title="Tenants"
        subtitle="Create and configure white-label advisors. Each tenant = one branded chat."
        actions={
          <button className="btn btn--primary" onClick={() => setShowCreate((v) => !v)}>
            {showCreate ? '− Cancel' : '+ New tenant'}
          </button>
        }
      />

      {/* ---------- Create form ---------- */}
      {showCreate && (
        <form onSubmit={submitCreate} className="card animate-in" style={{ marginBottom: 26 }}>
          <h3 style={{ fontSize: 16, marginBottom: 18 }}>Create a new tenant</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 16 }}>
            <Field label="Name" required>
              <input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Acme Legal" required />
            </Field>
            <Field label="Slug (URL id)"><input className="input" value={form.slug} onChange={(e) => setForm({ ...form, slug: e.target.value })} placeholder="acme" /></Field>
            <Field label="Brand color">
              <input type="color" className="input" style={{ height: 46, padding: 6 }} value={form.brand_color} onChange={(e) => setForm({ ...form, brand_color: e.target.value })} />
            </Field>
            <Field label="LLM provider">
              <select className="select" value={form.llm_provider} onChange={(e) => setForm({ ...form, llm_provider: e.target.value })}>
                {['local', 'openai', 'anthropic', 'google', 'groq', 'litellm'].map((p) => <option key={p}>{p}</option>)}
              </select>
            </Field>
            <Field label="LLM model"><input className="input" value={form.llm_model} onChange={(e) => setForm({ ...form, llm_model: e.target.value })} placeholder="qwen2.5:latest" /></Field>
            <Field label="Primary language">
              <select className="select" value={form.primary_lang} onChange={(e) => setForm({ ...form, primary_lang: e.target.value })}>
                <option value="en">English</option><option value="hi">हिन्दी</option>
              </select>
            </Field>
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 26, marginTop: 18 }}>
            <ToggleRow label="Legal advisor mode" value={form.legal_mode} onChange={(v) => setForm({ ...form, legal_mode: v })} />
            <ToggleRow label="Force citations" value={form.citation_forced} onChange={(v) => setForm({ ...form, citation_forced: v })} />
            <ToggleRow label="Enable voice" value={form.voice_enabled} onChange={(v) => setForm({ ...form, voice_enabled: v })} />
          </div>

          <Field label="Site sources (comma-separated URLs)">
            <textarea className="textarea" value={form.site_sources} onChange={(e) => setForm({ ...form, site_sources: e.target.value })} placeholder="https://constitutionofindia.net, https://..." />
          </Field>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 6 }}>
            <button type="button" className="btn btn--ghost" onClick={() => setShowCreate(false)}>Cancel</button>
            <button type="submit" className="btn btn--primary" disabled={creating}>{creating ? 'Creating…' : 'Create tenant'}</button>
          </div>
        </form>
      )}

      {/* ---------- Error / loading states ---------- */}
      {loading && <p style={{ color: 'var(--muted)' }}>Loading tenants…</p>}
      {error && (
        <div style={{ padding: 18, borderRadius: 14, border: '1px dashed rgba(251,113,133,0.35)', color: 'var(--danger)', fontSize: 14, marginBottom: 18 }}>{error}</div>
      )}

      {/* ---------- Table ---------- */}
      {!loading && tenants.length === 0 && !error && (
        <EmptyState
          icon="♢"
          title="No tenants yet"
          body="Create your first tenant to provision a white-label advisor — then upload its documents."
          cta="+ Create tenant"
          onClick={() => setShowCreate(true)}
        />
      )}

      {!loading && tenants.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {tenants.map((t) => {
            const isEditing = editingId === t.id;
            const d = draft[t.id] || t;
            return (
              <div key={t.id} className="card" style={{ padding: 20 }}>
                {/* Top row: identity + actions */}
                <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 14 }}>
                  <span
                    style={{
                      width: 40, height: 40, borderRadius: 12, display: 'grid', placeItems: 'center',
                      fontSize: 18, color: '#fff', fontWeight: 700,
                      background: `linear-gradient(135deg, ${t.brand_color || '#7c3aed'}, #4c1d95)`,
                    }}
                  >
                    {(t.name || 'T')[0]}
                  </span>
                  <div style={{ minWidth: 0 }}>
                    <div style={{ fontWeight: 700, color: 'var(--text)', fontSize: 15.5 }}>{t.name}</div>
                    <div style={{ fontSize: 12, color: 'var(--faint)' }}>slug: {t.slug || '—'}</div>
                  </div>
                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginLeft: 'auto' }}>
                    <span className="badge" title="LLM backend">{t.llm_provider || 'local'}</span>
                    {t.legal_mode && <span className="badge" style={{ color: '#c4b5fd', borderColor: 'rgba(124,58,237,.4)' }}>⚖ Legal</span>}
                    {t.citation_forced && <span className="badge" style={{ color: 'var(--info)', borderColor: 'rgba(96,165,250,.4)' }}>▰ Cites</span>}
                    {t.voice_enabled && <span className="badge" style={{ color: 'var(--success)', borderColor: 'rgba(52,211,153,.4)' }}>🎙 Voice</span>}
                  </div>
                </div>

                {/* Editing surface (inline) */}
                {isEditing ? (
                  <div style={{ marginTop: 16, borderTop: '1px solid var(--line)', paddingTop: 16 }}>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px,1fr))', gap: 12 }}>
                      <Field label="Name"><input className="input" value={d.name || ''} onChange={(e) => updateDraft(t.id, { name: e.target.value })} /></Field>
                      <Field label="Slug"><input className="input" value={d.slug || ''} onChange={(e) => updateDraft(t.id, { slug: e.target.value })} /></Field>
                      <Field label="Brand color"><input type="color" className="input" style={{ height: 44, padding: 5 }} value={d.brand_color || '#7c3aed'} onChange={(e) => updateDraft(t.id, { brand_color: e.target.value })} /></Field>
                      <Field label="Provider">
                        <select className="select" value={d.llm_provider} onChange={(e) => updateDraft(t.id, { llm_provider: e.target.value })}>
                          {['local', 'openai', 'anthropic', 'google', 'groq', 'litellm'].map((p) => <option key={p}>{p}</option>)}
                        </select>
                      </Field>
                      <Field label="Model"><input className="input" value={d.llm_model || ''} onChange={(e) => updateDraft(t.id, { llm_model: e.target.value })} /></Field>
                    </div>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 24, marginTop: 14 }}>
                      <ToggleRow label="Legal mode" value={!!d.legal_mode} onChange={(v) => updateDraft(t.id, { legal_mode: v })} />
                      <ToggleRow label="Force citations" value={!!d.citation_forced} onChange={(v) => updateDraft(t.id, { citation_forced: v })} />
                      <ToggleRow label="Voice" value={!!d.voice_enabled} onChange={(v) => updateDraft(t.id, { voice_enabled: v })} />
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 16 }}>
                      <button className="btn btn--ghost" onClick={() => setEditingId(null)}>Cancel</button>
                      <button className="btn btn--primary" onClick={() => saveEdit(t)} disabled={savingId === t.id}>
                        {savingId === t.id ? 'Saving…' : 'Save changes'}
                      </button>
                    </div>
                  </div>
                ) : (
                  <div style={{ display: 'flex', justifyContent: 'flex-between', gap: 10, marginTop: 14 }}>
                    <Link to={`/admin/tenants/${t.id}/documents`} className="btn btn--ghost" style={{ fontSize: 12.5 }}>
                      ▤ Documents
                    </Link>
                    <button className="btn btn--ghost" style={{ fontSize: 12.5 }} onClick={() => beginEdit(t)}>
                      ✎ Edit
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

// ---------- small re-usable building blocks -------------------------------

function Field({ label, children, ...rest }) {
  return (
    <label className="field" {...rest}>
      <span style={{ fontSize: 12, color: 'var(--muted)', fontWeight: 600 }}>{label}</span>
      {children}
    </label>
  );
}

function ToggleRow({ label, value, onChange }) {
  return (
    <label style={{ display: 'flex', alignItems: 'center', gap: 12, cursor: 'pointer', userSelect: 'none' }}>
      <span className={`toggle ${value ? 'on' : ''}`} onClick={(e) => { e.preventDefault(); onChange(!value); }} />
      <span style={{ fontSize: 13.5, color: 'var(--text)' }}>{label}</span>
    </label>
  );
}

function EmptyState({ icon, title, body, cta, onClick }) {
  return (
    <div className="card animate-in" style={{ textAlign: 'center', padding: 56, borderStyle: 'dashed' }}>
      <div style={{ fontSize: 44, marginBottom: 14, opacity: 0.85 }}>{icon}</div>
      <h3 style={{ fontSize: 18, marginBottom: 8 }}>{title}</h3>
      <p style={{ color: 'var(--muted)', fontSize: 14, maxWidth: 380, margin: '0 auto 22px', lineHeight: 1.6 }}>{body}</p>
      {cta && <button className="btn btn--primary" onClick={onClick}>{cta}</button>}
    </div>
  );
}