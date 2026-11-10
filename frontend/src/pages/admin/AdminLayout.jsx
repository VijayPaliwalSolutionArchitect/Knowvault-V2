// ============================================================================
// AdminLayout.jsx — Shell for every admin route (sidebar + content area).
// ============================================================================
// Provides the persistent navigation rail, active-route highlighting via
// NavLink, a top-right tenant/user chip, and global logout. Also hosts a
// small network poll so a backend 401 (token expired/revoked) transparently
// bounces the user back to login.
import { useEffect } from 'react';
import { NavLink, Outlet, useNavigate, Link } from 'react-router-dom';
import api, { setToken } from '../../api';

const NAV = [
  { to: '/admin', label: 'Dashboard', icon: '▦', end: true },
  { to: '/admin/tenants', label: 'Tenants', icon: '♢' },
  { to: '/admin/webhooks', label: 'Webhooks', icon: '⚡' },
  { to: '/admin/settings', label: 'Settings', icon: '⚙' },
];

export default function AdminLayout() {
  const navigate = useNavigate();

  // If any admin call returns 401, drop the token and go back to login.
  useEffect(() => {
    const id = api.interceptors.response.use(
      (r) => r,
      (err) => {
        if (err?.response?.status === 401) {
          setToken(null);
          navigate('/admin/login', { replace: true });
        }
        return Promise.reject(err);
      }
    );
    return () => api.interceptors.response.eject(id);
  }, [navigate]);

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'flex',
        background: 'var(--bg)',
        backgroundImage:
          'radial-gradient(60% 50% at 15% 0%, rgba(124,58,237,0.10) 0%, transparent 55%), radial-gradient(50% 40% at 90% 100%, rgba(56,189,248,0.06) 0%, transparent 60%)',
      }}
    >
      {/* ------------------------------- SIDEBAR ------------------------------- */}
      <aside
        style={{
          width: 230,
          flexShrink: 0,
          display: 'flex',
          flexDirection: 'column',
          borderRight: '1px solid var(--line)',
          background: 'rgba(20,20,31,0.6)',
          backdropFilter: 'blur(18px)',
          position: 'sticky',
          top: 0,
          height: '100vh',
          padding: '24px 16px',
        }}
      >
        <Link to="/" style={{ display: 'flex', alignItems: 'center', gap: 10, textDecoration: 'none', marginBottom: 30 }}>
          <span
            style={{
              width: 36, height: 36, borderRadius: 11, display: 'grid', placeItems: 'center',
              fontSize: 18, color: '#fff',
              background: 'linear-gradient(135deg,#7c3aed,#4c1d95)',
            }}
          >
            ⚖
          </span>
          <div style={{ lineHeight: 1.1 }}>
            <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, color: 'var(--text)' }}>KnowVault</div>
            <div style={{ fontSize: 11, color: 'var(--muted)' }}>Admin Console</div>
          </div>
        </Link>

        <nav style={{ display: 'flex', flexDirection: 'column', gap: 4, flex: 1 }}>
          {NAV.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.end}
              style={({ isActive }) => ({
                display: 'flex', alignItems: 'center', gap: 11,
                padding: '11px 14px', borderRadius: 12,
                textDecoration: 'none', fontSize: 14, fontWeight: 600,
                color: isActive ? '#fff' : 'var(--muted)',
                background: isActive ? 'linear-gradient(120deg, rgba(124,58,237,0.35), rgba(124,58,237,0.12))' : 'transparent',
                border: '1px solid ' + (isActive ? 'rgba(124,58,237,0.45)' : 'transparent'),
                transition: 'all .18s ease',
              })}
            >
              <span style={{ width: 18, textAlign: 'center', fontSize: 13 }}>{n.icon}</span>
              {n.label}
            </NavLink>
          ))}
        </nav>

        <div style={{ paddingTop: 16, borderTop: '1px solid var(--line)', display: 'flex', flexDirection: 'column', gap: 10 }}>
          <a href="/" className="btn btn--ghost" style={{ justifyContent: 'center', fontSize: 12.5 }}>← Back to chat</a>
          <button
            onClick={() => { setToken(null); navigate('/admin/login'); }}
            className="btn btn--danger"
            style={{ justifyContent: 'center', fontSize: 12.5 }}
          >
            Log out
          </button>
        </div>
      </aside>

      {/* ------------------------------- CONTENT ------------------------------- */}
      <main style={{ flex: 1, padding: 'clamp(20px, 4vw, 40px)', minWidth: 0 }}>
        <Outlet />
      </main>
    </div>
  );
}