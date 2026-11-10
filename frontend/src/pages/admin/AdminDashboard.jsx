// ============================================================================
// AdminDashboard.jsx — Stats overview at a glance.
// ============================================================================
// Fetches /admin/stats and renders a grid of stat cards (tenants, documents,
// chunks, conversations, usage). Handles the loading + offline states so the
// dashboard never renders half-broken.
import { useEffect, useState } from 'react';
import { adminApi } from '../../api';
import { toast } from '../../components/ui/ToastHost';
import PageHeader from '../../components/admin/PageHeader';
import StatCard from '../../components/admin/StatCard';

export default function AdminDashboard() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let alive = true;
    adminApi
      .stats()
      .then((s) => alive && setStats(s))
      .catch((err) => {
        if (!alive) return;
        setError('Could not load dashboard stats. Is the backend online?');
        toast('error', 'Stats unavailable — backend offline');
      })
      .finally(() => alive && setLoading(false));
    return () => { alive = false; };
  }, []);

  // Show stat grid (uses graceful placeholders when stats are still null).
  const s = stats || {};

  return (
    <div>
      <PageHeader title="Dashboard" subtitle="Live health of your KnowVault deployment." />

      {loading && <LineSkeleton count={5} />}

      {error && (
        <div
          style={{
            padding: '22px',
            borderRadius: 16,
            border: '1px dashed rgba(251,113,133,0.35)',
            background: 'rgba(251,113,133,0.06)',
            color: 'var(--danger)',
            fontSize: 14,
            textAlign: 'center',
            marginTop: 16,
          }}
        >
          {error}
        </div>
      )}

      {!loading && (
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
            gap: 16,
            marginTop: 24,
          }}
        >
          <StatCard label="Tenants" value={s.tenants ?? '—'} icon="♢" />
          <StatCard label="Documents" value={s.documents ?? '—'} icon="▤" />
          <StatCard label="Chunks" value={s.chunks ?? '—'} icon="▦" />
          <StatCard label="Conversations" value={s.conversations ?? '—'} icon="💬" />
          <StatCard label="Usage (tokens)" value={fmtInt(s.usage) ?? '—'} icon="⚡" />
        </div>
      )}

      {!loading && !error && (
        <div className="card animate-in" style={{ marginTop: 32, borderStyle: 'dashed', borderColor: 'var(--line-strong)' }}>
          <p style={{ color: 'var(--muted)', fontSize: 13.5, lineHeight: 1.7 }}>
            <strong style={{ color: 'var(--text)' }}>Quick start:</strong> Add a tenant in{' '}
            <em>Tenants</em>, upload its documents, then share the white-label chat link — each tenant gets its
            own branded advisor with citations and optional legal mode.
          </p>
        </div>
      )}
    </div>
  );
}

// ---------- tiny helpers -----------------------------------------------

function fmtInt(n) {
  if (n === null || n === undefined) return null;
  return Number(n).toLocaleString('en-IN');
}

// Skeleton bars shown while stats load (skeletal polish).
function LineSkeleton({ count = 5 }) {
  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px,1fr))', gap: 16, marginTop: 24 }}>
      {Array.from({ length: count }).map((_, i) => (
        <div
          key={i}
          style={{
            height: 96,
            borderRadius: 16,
            background: 'linear-gradient(110deg, rgba(255,255,255,0.03) 8%, rgba(255,255,255,0.08) 18%, rgba(255,255,255,0.03) 33%)',
            backgroundSize: '200% 100%',
            animation: 'shimmer 1.4s linear infinite',
          }}
        />
      ))}
      <style>{`@keyframes shimmer { to { background-position: -200% 0; } }`}</style>
    </div>
  );
}