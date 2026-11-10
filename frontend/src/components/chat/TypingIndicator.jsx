// ============================================================================
// TypingIndicator.jsx — "assistant is drafting" bubbles shown while awaiting
// the backend answer (or during the simulated streaming reveal).
// ============================================================================
export default function TypingIndicator({ label = 'Drafting an answer', brandColor = '#7c3aed' }) {
  return (
    <div style={{ display: 'flex', gap: 12, maxWidth: 760, marginInline: 'auto', alignItems: 'flex-start' }}>
      {/* Small brand avatar */}
      <div
        style={{
          width: 38,
          height: 38,
          borderRadius: 13,
          flexShrink: 0,
          display: 'grid',
          placeItems: 'center',
          fontSize: 19,
          color: '#fff',
          background: `linear-gradient(135deg, ${brandColor}, #4c1d95)`,
          boxShadow: '0 6px 18px -6px rgba(124,58,237,0.7)',
        }}
      >
        ⚖
      </div>
      <div
        style={{
          padding: '14px 18px',
          borderRadius: '18px 18px 18px 4px',
          background: 'linear-gradient(165deg, rgba(255,255,255,0.06), rgba(255,255,255,0.02))',
          border: '1px solid var(--line)',
        }}
      >
        <span
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 8,
            fontSize: 12.5,
            color: 'var(--muted)',
          }}
        >
          <span className="typing-dot" />
          <span className="typing-dot" />
          <span className="typing-dot" />
          {label}
        </span>
      </div>
    </div>
  );
}