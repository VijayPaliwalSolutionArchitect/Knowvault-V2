// ============================================================================
// AdminDocuments.jsx — Per-tenant document management.
// ============================================================================
// Lists a tenant's documents, uploads a file (multipart), or ingests by URL.
// Each document shows its processing status badge. This is where the RAG
// knowledge base is fed — the source of truth for grounded citations.
import { useEffect, useRef, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { adminApi } from '../../api';
import { toast } from '../../components/ui/ToastHost';
import PageHeader from '../../components/admin/PageHeader';

const STATUS_STYLE = {
  ready: { color: 'var(--success)', bg: 'rgba(52,211,153,0.12)', border: 'rgba(52,211,153,0.35)' },
  processing: { color: 'var(--warning)', bg: 'rgba(251,191,36,0.10)', border: 'rgba(251,191,36,0.35)' },
  error: { color: 'var(--danger)', bg: 'rgba(251,113,133,0.10)', border: 'rgba(251,113,133,0.35)' },
  pending: { color: 'var(--info)', bg: 'rgba(96,165,250,0.10)', border: 'rgba(96,165,250,0.35)' },
};

export default function AdminDocuments() {
  const { id } = useParams(); // tenant id from route
  const [tenant, setTenant] = useState(null);
  const [docs, setDocs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Upload state
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const fileRef = useRef(null);

  // URL ingest state
  const [url, setUrl] = useState('');
  const [ingesting, setIngesting] = useState(false);

  const load = () => {
    setLoading(true);
    adminApi
      .listTenants()
      .then((rows) => setTenant(rows.find((r) => String(r.id) === String(id))))
      .catch(() => {});
    adminApi
      .documents(id)
      .then((rows) => setDocs(rows))
      .catch(() => setError('Could not load documents — backend offline.'))
      .finally(() => setLoading(false));
  };
  useEffect(load, [id]);

  // ---- Upload file --------------------------------------------------------
  const onFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setProgress(0);
    try {
      await adminApi.uploadDocument(id, file, (ev) => {
        if (ev.total) setProgress(Math.round((ev.loaded / ev.total) * 100));
      });
      toast('success', `"${file.name}" uploaded and queued for indexing`);
      fileRef.current.value = '';
      load();
    } catch (err) {
      toast('error', err?.response?.data?.detail || 'Upload failed');
    } finally {
      setUploading(false);
      setProgress(0);
    }
  };

  // ---- Ingest by URL ------------------------------------------------------
  const ingestUrl = async (e) => {
    e.preventDefault();
    if (!url.trim() || ingesting) return;
    setIngesting(true);
    try {
      await adminApi.ingestUrl(id, url.trim());
      toast('success', 'URL queued for ingestion');
      setUrl('');
      load();
    } catch (err) {
      toast('error', err?.response?.data?.detail || 'Failed to ingest URL');
    } finally {
      setIngesting(false);
    }
  };

  return (
    <div>
      <PageHeader
        title={tenant ? `Documents — ${tenant.name}` : 'Documents'}
        subtitle="Feed the tenant knowledge base. Files are parsed, chunked, and embedded into the RAG engine."
        actions={
          <Link to="/admin/tenants" className="btn btn--ghost" style={{ fontSize: 12.5 }}>← Tenants</Link>
        }
      />

      {/* Upload + URL ingest card */}
      <div className="card" style={{ marginBottom: 24 }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px,1fr))', gap: 20 }}>
          {/* File upload */}
          <div>
            <h4 style={{ fontSize: 14, marginBottom: 12 }}>Upload file</h4>
            <label
              style={{
                display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10,
                padding: 24, borderRadius: 16, border: '1.5px dashed var(--line-strong)',
                cursor: 'pointer', textAlign: 'center', transition: 'all .2s ease',
                background: 'rgba(124,58,237,0.04)',
              }}
              onMouseEnter={(e) => (e.currentTarget.style.borderColor = '#7c3aed')}
              onMouseLeave={(e) => (e.currentTarget.style.borderColor = 'var(--line-strong)')}
            >
              <input ref={fileRef} type="file" accept=".pdf,.docx,.txt,.md" onChange={onFile} style={{ display: 'none' }} />
              <span style={{ fontSize: 30, opacity: 0.7 }}>⤴</span>
              <span style={{ fontSize: 13.5, color: 'var(--muted)' }}>
                {uploading ? `Uploading… ${progress}%` : 'Click to upload (PDF, DOCX, TXT, MD)'}
              </span>
            </label>
            {uploading && (
              <div style={{ height: 5, borderRadius: 4, background: 'var(--line)', marginTop: 10, overflow: 'hidden' }}>
                <div style={{ height: '100%', width: `${progress}%`, background: '#7c3aed', transition: 'width .2s' }} />
              </div>
            )}
          </div>

          {/* URL ingest */}
          <form onSubmit={ingestUrl} style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 10 }}>
            <h4 style={{ fontSize: 14 }}>Ingest by URL</h4>
            <input className="input" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://example.com/legal-doc.pdf" />
            <button type="submit" className="btn btn--primary" disabled={ingesting || !url.trim()}>
              {ingesting ? 'Ingesting…' : 'Fetch & ingest'}
            </button>
          </form>
        </div>
      </div>

      {/* Docs list */}
      {loading && <p style={{ color: 'var(--muted)' }}>Loading documents…</p>}
      {error && (
        <div style={{ padding: 18, borderRadius: 14, border: '1px dashed rgba(251,113,133,0.35)', color: 'var(--danger)', fontSize: 14, marginBottom: 18 }}>{error}</div>
      )}

      {!loading && !error && docs.length === 0 && (
        <div className="card animate-in" style={{ textAlign: 'center', padding: 52, borderStyle: 'dashed' }}>
          <div style={{ fontSize: 40, marginBottom: 12 }}>▤</div>
          <h3 style={{ fontSize: 17, marginBottom: 6 }}>No documents indexed yet</h3>
          <p style={{ color: 'var(--muted)', fontSize: 14, maxWidth: 380, margin: '0 auto' }}>
            Upload your first legal PDF or connect a source URL above. Once processed, these
            documents power the grounded answers and citations in chat.
          </p>
        </div>
      )}

      {!loading && docs.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {docs.map((d) => {
            const st = STATUS_STYLE[d.status] || STATUS_STYLE.pending;
            return (
              <div key={d.id} className="card" style={{ padding: '16px 20px', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 14 }}>
                <span style={{ fontSize: 20, opacity: 0.75 }}>▤</span>
                <div style={{ flex: 1, minWidth: 160 }}>
                  <div style={{ fontWeight: 600, color: 'var(--text)', fontSize: 14 }}>{d.filename || d.original_name || d.title || 'Untitled'}</div>
                  <div style={{ fontSize: 12, color: 'var(--faint)', marginTop: 2 }}>
                    {d.type || 'document'} · {d.chunk_count != null ? `${d.chunk_count} chunks` : ''} · {fmtSize(d.size)}
                  </div>
                </div>
                <span className="badge" style={{ color: st.color, borderColor: st.border, background: st.bg }}>
                  {d.status || 'pending'}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

function fmtSize(bytes) {
  if (!bytes) return '—';
  const kb = bytes / 1024;
  return kb > 1024 ? `${(kb / 1024).toFixed(1)} MB` : `${kb.toFixed(0)} KB`;
}