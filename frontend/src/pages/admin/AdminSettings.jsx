// ============================================================================
// AdminSettings.jsx — Raw .env-driven configuration viewer.
// ============================================================================
// Renders whatever /admin/settings returns (the backend exposes its .env-tuned
// config: LLM provider/model, temperature, voice engine, languages, DB, etc.)
// grouped into friendly sections. Because the contract says "show the raw
// .env-driven config", we display every key/value read-only with copy — plus
// a snackbar-safe copy of the whole payload as JSON.
import { useEffect, useState } from 'react';
import { adminApi } from '../../api';
import { toast } from '../../components/ui/ToastHost';
import PageHeader from '../../components/admin/PageHeader';

const SECTION_LABELS = [
  ['app', 'Application'],
  ['llm', 'LLM Engine'],
  ['voice', 'Voice engine'],
  ['language', 'Languages'],
  ['db', 'Database'],
  ['rag', 'Retrieval (RAG)'],
  ['security', 'Security'],
  ['webhooks', 'Webhooks'],
];

// A few settings are secrets — redact their values in the UI.
const REDACT = ['secret', 'password', 'token', 'key'];

function groupSettings(obj, prefix = '') {
  // Flatten into { section, pairs:[{key,value}] } where section is the dot-
  // prefix segment, preserving the raw key name for fidelity.
  const sections = {};
  const walk = (o, base) => {
    const current = base || '';
    if (o && typeof o === 'object' && !Array.isArray(o)) {
      for (const [k, v] of Object.entries(o)) {
        const keyPath = current ? `${current}.${k}` : k;
        if (v && typeof v === 'object' && !Array.isArray(v)) {
          walk(v, keyPath);
        } else {
          const seg = keyPath.split('.')[0];
          const label = SECTION_LABELS.find(([s]) => s === seg);
          const section = (label?.[1]) || (base ? base.split('.')[0] : 'General').replace(/^\w/, (c) => c.toUpperCase());
          (sections[section] = sections[section] || []).push({ key: keyPath, value: v });
        }
      }
    }
  };
  walk(obj, prefix);
  return sections;
}

export default function AdminSettings() {
  const [settings, setSettings] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [copying, setCopying] = useState(false);

  useEffect(() => {
    let alive = true;
    adminApi
      .settings()
      .then((s) => alive && setSettings(s))
      .catch(() => {
        if (!alive) return;
        setError('Could not load settings — backend offline.');
        toast('error', 'Settings unavailable (backend offline)');
      })
      .finally(() => alive && setLoading(false));
    return () => { alive = false; };
  }, []);

  const sections = settings ? groupSettings(settings) : {};

  const copyAll = async () => {
    setCopying(true);
    try {
      await navigator.clipboard.writeText(JSON.stringify(settings, null, 2));
      toast('success', 'Full config copied as JSON');
    } catch {
      toast('error', 'Clipboard unavailable');
    } finally {
      setCopying(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Settings"
        subtitle="Runtime configuration sourced from the backend's .env — read-only view."
        actions={<button className="btn btn--ghost" onClick={copyAll} disabled={copying || !settings}>{copying ? 'Copying…' : '⧉ Copy all as JSON'}</button>}
      />

      {loading && <p style={{ color: 'var(--muted)' }}>Loading settings…</p>}
      {error && (
        <div style={{ padding: 18, borderRadius: 14, border: '1px dashed rgba(251,113,133,0.35)', color: 'var(--danger)', fontSize: 14, marginBottom: 18 }}>{error}</div>
      )}

      {!loading && settings && Object.keys(sections).length === 0 && error === '' && (
        <div className="card" style={{ textAlign: 'center', padding: 48 }}>
          <p style={{ color: 'var(--muted)' }}>No settings returned by the backend.</p>
        </div>
      )}

      {!loading && settings && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18, marginTop: 8 }}>
          {Object.entries(sections).map(([title, pairs]) => (
            <div key={title} className="card" style={{ padding: 0, overflow: 'hidden' }}>
              <div style={{ padding: '15px 20px', borderBottom: '1px solid var(--line)', display: 'flex', alignItems: 'center', gap: 10 }}>
                <span className="badge" style={{ color: '#c4b5fd', borderColor: 'rgba(124,58,237,.35)' }}>{title}</span>
              </div>
              <div style={{ padding: '6px 20px' }}>
                {pairs.map((p, i) => (
                  <div key={i} style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 12, padding: '10px 0', borderBottom: i < pairs.length - 1 ? '1px solid var(--line)' : 'none' }}>
                    <span title={p.key} style={{ width: 190, minWidth: 140, fontSize: 12.5, color: 'var(--muted)', fontFamily: 'var(--font-mono)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      {p.key}
                    </span>
                    <code style={{ flex: 1, fontSize: 13, color: 'var(--text)', wordBreak: 'break-all' }}>
                      {isRedacted(p.key, p.value) ? '••••••••••••' : String(p.value)}
                    </code>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// Redact secret-looking keys regardless of value.
function isRedacted(key, value) {
  const k = key.toLowerCase();
  if (REDACT.some((s) => k.includes(s)) && typeof value === 'string' && value) return true;
  return false;
}