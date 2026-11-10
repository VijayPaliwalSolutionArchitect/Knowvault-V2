// ============================================================================
// ToastHost.jsx — Lightweight global toast/message host.
// ============================================================================
// Any component can raise a toast by dispatching a window CustomEvent:
//   window.dispatchEvent(new CustomEvent('kv:toast', { detail: { kind, message } }))
// Kinds: 'success' | 'error' | 'info'. This keeps messaging decoupled from
// context/prop-drilling — a true cross-cutting concern for a multi-pane app.
import { useEffect, useState, useCallback } from 'react';

const ICONS = {
  success: '✓',
  error: '!',
  info: 'ℹ',
};

export default function ToastHost() {
  const [toasts, setToasts] = useState([]);

  // Remove a toast by key after showing.
  const dismiss = useCallback((key) => {
    setToasts((cur) => cur.filter((t) => t.key !== key));
  }, []);

  useEffect(() => {
    // Subscribe to the global toast bus.
    const onToast = (ev) => {
      const { kind = 'info', message } = ev.detail || {};
      const key = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      setToasts((cur) => [...cur, { key, kind, message }]);
      // Auto-dismiss after 4s (errors linger a touch longer).
      setTimeout(() => dismiss(key), kind === 'error' ? 6000 : 4000);
    };
    window.addEventListener('kv:toast', onToast);
    return () => window.removeEventListener('kv:toast', onToast);
  }, [dismiss]);

  return (
    <div
      role="status"
      aria-live="polite"
      style={{
        position: 'fixed',
        top: 18,
        right: 18,
        zIndex: 9999,
        display: 'flex',
        flexDirection: 'column',
        gap: 10,
        maxWidth: 360,
      }}
    >
      {toasts.map((t) => (
        <div
          key={t.key}
          onClick={() => dismiss(t.key)}
          className="glass animate-in"
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 12,
            padding: '13px 16px',
            borderRadius: 14,
            borderLeft: `3px solid ${
              t.kind === 'success' ? 'var(--success)' : t.kind === 'error' ? 'var(--danger)' : 'var(--info)'
            }`,
            cursor: 'pointer',
          }}
        >
          <span
            style={{
              width: 22,
              height: 22,
              borderRadius: '50%',
              display: 'grid',
              placeItems: 'center',
              fontSize: 12,
              fontWeight: 700,
              color: '#0b0b14',
              background: t.kind === 'success' ? 'var(--success)' : t.kind === 'error' ? 'var(--danger)' : 'var(--info)',
              flexShrink: 0,
            }}
          >
            {ICONS[t.kind] || ICONS.info}
          </span>
          <span style={{ fontSize: 13.5, color: 'var(--text)', lineHeight: 1.45 }}>{t.message}</span>
        </div>
      ))}
    </div>
  );
}

// Convenience helper so callers can raise a toast with one tiny import.
export function toast(kind, message) {
  window.dispatchEvent(new CustomEvent('kv:toast', { detail: { kind, message } }));
}