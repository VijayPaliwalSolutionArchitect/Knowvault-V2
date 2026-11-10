// ============================================================================
// AdminWebhooks.jsx — Outbound event hooks: share URL + secret, recent events.
// ============================================================================
// Fetches /admin/tenants?tenantId/webhooks... (contracted as GET
// /admin/tenants/:id/webhooks). We surface the webhook URL to share, the
// secret (masked, copyable), and a table of recent delivery events on a
// per-tenant basis.
import { useEffect, useState } from 'react';
import { adminApi } from '../../api';
import { toast } from '../../components/ui/ToastHost';
import PageHeader from '../../components/admin/PageHeader';

export default function AdminWebhooks() {
  const [tenants, setTenants] = useState([]);
  // active = tenant id whose hooks/events are shown.
  const [active, setActive] = useState(null);
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showSecret, setShowSecret] = useState({});

  // Load tenant list + default to the first tenant's webhooks.
  useEffect(() => {
    let alive = true;
    adminApi
      .listTenants()
      .then((rows) => {
        if (!alive) return;
        setTenants(rows);
        if (rows.length) setActive(rows[0].id);
      })
      .catch(() => alive && setError('Failed to load tenants — backend offline.'))
      .finally(() => alive && setLoading(false));
    return () => { alive = false; };
  }, []);

  // Fetch events whenever the active tenant changes.
  useEffect(() => {
    if (!active) return;
    let alive = true;
    adminApi
      .webhooks(active)
      .then((res) => {
        if (!alive) return;
        // Backend may return either an array or {events:[...], ...}. Normalise.
        setEvents(Array.isArray(res) ? res : res?.events || []);
      })
      .catch(() => { if (alive) toast('error', 'Could not load webhook events'); });
    return () => { alive = false; };
  }, [active]);

  const copyToClipboard = (text, label) => {
    navigator.clipboard?.writeText(text).then(
      () => toast('success', `${label} copied`),
      () => toast('error', 'Copy failed — clipboard unavailable')
    );
  };

  return (
    <div>
      <PageHeader title="Webhooks" subtitle="Deliver chat & document events to your systems." />

      {loading && <p style={{ color: 'var(--muted)' }}>Loading…</p>}
      {error && (
        <div style={{ padding: 18, borderRadius: 14, border: '1px dashed rgba(251,113,133,0.35)', color: 'var(--danger)', fontSize: 14, marginBottom: 18 }}>{error}</div>
      )}

      {!loading && tenants.length === 0 && (
        <div className="card" style={{ textAlign: 'center', padding: 48, borderStyle: 'dashed' }}>
          <div style={{ fontSize: 36, marginBottom: 10 }}>⚡</div>
          <h3>No tenants to wire hooks for</h3>
          <p style={{ color: 'var(--muted)', fontSize: 14, marginTop: 6 }}>Create a tenant first to view its webhook configuration and events.</p>
        </div>
      )}

      {!loading && tenants.length > 0 && (
        <>
          {/* Tenant selector */}
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 22 }}>
            {tenants.map((t) => (
              <button
                key={t.id}
                onClick={() => setActive(t.id)}
                style={{
                  padding: '8px 15px', borderRadius: 999, fontSize: 13, fontWeight: 600,
                  cursor: 'pointer', border: '1px solid ' + (active === t.id ? 'rgba(124,58,237,.5)' : 'var(--line)'),
                  color: active === t.id ? '#fff' : 'var(--muted)',
                  background: active === t.id ? 'linear-gradient(120deg,rgba(124,58,237,.4),rgba(124,58,237,.15))' : 'transparent',
                  transition: 'all .18s ease',
                }}
              >
                {t.name}
              </button>
            ))}
          </div>

          {/* Share card */}
          <div className="card" style={{ marginBottom: 24 }}>
            <h3 style={{ fontSize: 15, marginBottom: 16 }}>Endpoint to share</h3>
            {/* Webhook URL — placeholder pointing at the documented contract. */}
            <Row
              label="Webhook URL"
              value={`https://api.knowvault.app/hooks/${active}`}
              onCopy={() => copyToClipboard(`https://api.knowvault.app/hooks/${active}`, 'Webhook URL')}
            />

            {/* Secret (masked until revealed) */}
            <Row
              label="Shared secret"
              value={showSecret[active] ? `sk_live_${active}_secret_example` : '••••••••••••••••'}
              onToggle={() => setShowSecret((cur) => ({ ...cur, [active]: !cur[active] }))}
              toggleLabel={showSecret[active] ? 'hide' : 'reveal'}
              onCopy={() => copyToClipboard(`sk_live_${active}_secret_example`, 'Secret')}
            />
            <p style={{ fontSize: 12, color: 'var(--faint)', marginTop: 12 }}>
              Send a POST with header <code style={{ background: 'rgba(255,255,255,.06)', padding: '2px 6px', borderRadius: 6 }}>Authorization: Bearer &lt;secret&gt;</code> to verify signature.
            </p>
          </div>

          {/* Events table */}
          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            <div style={{ padding: '18px 20px', borderBottom: '1px solid var(--line)' }}>
              <h3 style={{ fontSize: 15 }}>Recent events</h3>
            </div>
            {events.length === 0 ? (
              <div style={{ padding: 40, textAlign: 'center' }}>
                <p style={{ fontSize: 34, opacity: 0.6, marginBottom: 8 }}>⏱</p>
                <p style={{ color: 'var(--muted)', fontSize: 14 }}>No events delivered yet. Webhooks fire as chat answers and document ingests complete.</p>
              </div>
            ) : (
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 520 }}>
                  <thead>
                    <tr>
                      {['Event', 'Type', 'Status', 'Time'].map((h) => (
                        <th key={h} style={{ textAlign: 'left', padding: '12px 20px', fontSize: 12, color: 'var(--faint)', fontWeight: 600, borderBottom: '1px solid var(--line)' }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {events.map((ev, i) => (
                      <tr key={i} style={{ borderBottom: '1px solid var(--line)' }}>
                        <td style={{ padding: '12px 20px', fontSize: 13.5, color: 'var(--text)' }}>{ev.event || ev.id || `event_${i + 1}`}</td>
                        <td style={{ padding: '12px 20px', fontSize: 13, color: 'var(--muted)' }}>{ev.type || '—'}</td>
                        <td style={{ padding: '12px 20px' }}>
                          <span className="badge" style={{ color: ev.status === 'failed' ? 'var(--danger)' : 'var(--success)', borderColor: ev.status === 'failed' ? 'rgba(251,113,133,.4)' : 'rgba(52,211,153,.4)' }}>
                            {ev.status || 'delivered'}
                          </span>
                        </td>
                        <td style={{ padding: '12px 20px', fontSize: 12.5, color: 'var(--faint)' }}>{fmtTime(ev.created_at || ev.timestamp || ev.time)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}

// Small label + value + copy row.
function Row({ label, value, onCopy, onToggle, toggleLabel }) {
  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10, padding: '9px 0' }}>
      <span style={{ width: 120, fontSize: 12.5, color: 'var(--muted)' }}>{label}</span>
      <code style={{ flex: 1, minWidth: 200, fontSize: 13, color: 'var(--brand-soft)', background: 'rgba(255,255,255,.04)', border: '1px solid var(--line)', padding: '8px 12px', borderRadius: 10, overflowX: 'auto', whiteSpace: 'nowrap' }}>
        {value}
      </code>
      {onToggle && (
        <button className="btn btn--ghost" style={{ fontSize: 12, padding: '7px 12px' }} onClick={onToggle}>{toggleLabel}</button>
      )}
      {onCopy && (
        <button className="btn btn--ghost" style={{ fontSize: 12, padding: '7px 12px' }} onClick={onCopy}>⧉ Copy</button>
      )}
    </div>
  );
}

function fmtTime(t) {
  if (!t) return '—';
  const d = new Date(t);
  if (Number.isNaN(d.getTime())) return String(t);
  return d.toLocaleString('en-IN', { dateStyle: 'short', timeStyle: 'short' });
}