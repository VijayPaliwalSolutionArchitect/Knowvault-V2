// ============================================================================
// LoginPage.jsx — Admin authentication gate.
// ============================================================================
// Asks for email + password, POSTs /auth/login, and on success stores the
// token (api.js's setToken) before navigating into the admin cluster. Any
// failure — bad credentials, or a backend that's fully offline — renders a
// friendly inline error so nothing silently hangs.
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { authApi, setToken } from '../../api';
import { toast } from '../../components/ui/ToastHost';
import { BrandAvatar } from '../../components/chat/MessageBubble';

export default function LoginPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      const res = await authApi.login(email, password);
      setToken(res.access_token); // api.js already does this; kept explicit
      toast('success', `Welcome back, ${res.user?.full_name || res.user?.email || 'Admin'}`);
      navigate('/admin', { replace: true });
    } catch (err) {
      setError(err?.response?.status === 401 || /password|credential|invalid/i.test(String(err?.message))
        ? 'Invalid email or password.'
        : (err.response?.data?.detail) || 'Cannot reach the admin API. Is the backend running on :8090?');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="app-backdrop" style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', padding: 20 }}>
      <form
        onSubmit={submit}
        className="glass animate-in"
        style={{ width: '100%', maxWidth: 400, padding: '40px 34px', borderRadius: 26 }}
      >
        <div style={{ textAlign: 'center', marginBottom: 28 }}>
          <div style={{ display: 'inline-flex', marginBottom: 16 }}>
            <BrandAvatar brandColor="#7c3aed" size={56} />
          </div>
          <h1 style={{ fontSize: 24, marginBottom: 6 }}>Admin Console</h1>
          <p style={{ color: 'var(--muted)', fontSize: 13.5 }}>
            Sign in to manage tenants, documents & the KnowVault engine.
          </p>
        </div>

        {error && (
          <div
            className="animate-in"
            style={{
              padding: '11px 14px',
              marginBottom: 18,
              borderRadius: 12,
              border: '1px solid rgba(251,113,133,0.35)',
              background: 'rgba(251,113,133,0.08)',
              color: 'var(--danger)',
              fontSize: 13,
            }}
          >
            {error}
          </div>
        )}

        <div className="field">
          <label htmlFor="email">Email</label>
          <input
            id="email"
            type="email"
            className="input"
            placeholder="admin@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoFocus
          />
        </div>

        <div className="field">
          <label htmlFor="pw">Password</label>
          <input
            id="pw"
            type="password"
            className="input"
            placeholder="••••••••"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </div>

        <button type="submit" className="btn btn--primary btn--lg btn--block" disabled={busy}>
          {busy ? 'Signing in…' : 'Sign in'}
        </button>

        <p style={{ textAlign: 'center', marginTop: 20, fontSize: 12, color: 'var(--faint)' }}>
          Returning to the advisor?{' '}
          <a href="/" style={{ color: 'var(--brand-soft)', textDecoration: 'none' }}>Go to chat →</a>
        </p>
      </form>
    </div>
  );
}