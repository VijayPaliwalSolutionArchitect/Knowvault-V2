// ============================================================================
// AdminLayout.jsx — Shell for every admin route (with ErrorBoundary & navigation).
// ============================================================================
import React, { useEffect } from 'react';
import { NavLink, Outlet, useNavigate, Link } from 'react-router-dom';
import api, { setToken } from '../../api';

class AdminErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('[Admin Layout Error]', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: 40, color: 'var(--text)', background: 'var(--bg)', minHeight: '100vh' }}>
          <div className="card" style={{ padding: 32, maxWidth: 600, margin: '40px auto', borderRadius: 14 }}>
            <h2 style={{ color: '#ef4444', margin: '0 0 12px 0' }}>Admin Screen Error</h2>
            <p style={{ color: 'var(--muted)', fontSize: 14, lineHeight: 1.6 }}>
              {this.state.error?.message || 'An unexpected rendering error occurred in this view.'}
            </p>
            <button
              className="btn btn--primary"
              onClick={() => {
                this.setState({ hasError: false, error: null });
                window.location.reload();
              }}
              style={{ marginTop: 16 }}
            >
              🔄 Reload View
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

const NAV = [
  { to: '/admin', label: 'Dashboard', icon: '▦', end: true },
  { to: '/admin/tenants', label: 'Tenants', icon: '♢' },
  { to: '/admin/connectors', label: 'Connectors', icon: '⚡' },
  { to: '/admin/evals', label: 'Evals Gate', icon: '🛡️' },
  { to: '/admin/webhooks', label: 'Webhooks', icon: '🔗' },
  { to: '/admin/settings', label: 'Settings', icon: '⚙' },
];

export default function AdminLayout() {
  const navigate = useNavigate();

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
    <AdminErrorBoundary>
      <div
        style={{
          minHeight: '100vh',
          display: 'flex',
          background: 'var(--bg)',
          backgroundImage:
            'radial-gradient(60% 50% at 15% 0%, rgba(124,58,237,0.10) 0%, transparent 55%), radial-gradient(50% 40% at 90% 100%, rgba(56,189,248,0.06) 0%, transparent 60%)',
        }}
      >
        {/* SIDEBAR */}
        <aside
          style={{
            width: 240,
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
          <div style={{ marginBottom: 28, padding: '0 8px' }}>
            <Link to="/" style={{ textDecoration: 'none', color: 'inherit' }}>
              <h2 style={{ fontSize: 18, fontWeight: 700, margin: 0, letterSpacing: -0.5 }}>
                <span style={{ color: 'var(--accent)' }}>Know</span>Vault V3
              </h2>
            </Link>
            <div style={{ fontSize: 11, color: 'var(--muted)', marginTop: 4 }}>
              SHIVAM Platform Admin
            </div>
          </div>

          <nav style={{ display: 'flex', flexDirection: 'column', gap: 4, flex: 1 }}>
            {NAV.map((n) => (
              <NavLink
                key={n.to}
                to={n.to}
                end={n.end}
                style={({ isActive }) => ({
                  display: 'flex',
                  alignItems: 'center',
                  gap: 10,
                  padding: '9px 12px',
                  borderRadius: 8,
                  fontSize: 13,
                  fontWeight: isActive ? 600 : 500,
                  color: isActive ? 'var(--text)' : 'var(--muted)',
                  background: isActive ? 'rgba(59,130,246,0.15)' : 'transparent',
                  borderLeft: isActive ? '3px solid var(--accent)' : '3px solid transparent',
                  textDecoration: 'none',
                  transition: 'all 0.15s ease',
                })}
              >
                <span>{n.icon}</span>
                <span>{n.label}</span>
              </NavLink>
            ))}
          </nav>

          <div style={{ borderTop: '1px solid var(--line)', paddingTop: 16, marginTop: 'auto' }}>
            <Link
              to="/"
              style={{
                display: 'block',
                textAlign: 'center',
                fontSize: 12,
                color: 'var(--accent)',
                textDecoration: 'none',
                marginBottom: 10,
              }}
            >
              ← Open Client Org Portal
            </Link>
          </div>
        </aside>

        {/* MAIN CONTENT AREA */}
        <main style={{ flex: 1, padding: '32px 40px', overflowY: 'auto' }}>
          <Outlet />
        </main>
      </div>
    </AdminErrorBoundary>
  );
}
