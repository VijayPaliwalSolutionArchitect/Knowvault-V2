// ============================================================================
// StatCard.jsx — A single dashboard metric card.
// ============================================================================
// Small, on-brand visual: an icon chip, a big number, and a caption. The icon
// sits in a subtle brand-tinted tile to echo the dark+glass aesthetic.
export default function StatCard({ label, value, icon }) {
  return (
    <div className="card" style={{ padding: 22, display: 'flex', flexDirection: 'column', gap: 14, minHeight: 110 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        <span
          style={{
            width: 34,
            height: 34,
            borderRadius: 10,
            display: 'grid',
            placeItems: 'center',
            fontSize: 15,
            color: '#c4b5fd',
            background: 'linear-gradient(135deg, rgba(124,58,237,0.28), rgba(124,58,237,0.08))',
            border: '1px solid rgba(124,58,237,0.25)',
          }}
        >
          {icon}
        </span>
        <span style={{ fontSize: 13, color: 'var(--muted)', fontWeight: 600, letterSpacing: '.02em' }}>
          {label}
        </span>
      </div>
      <div style={{ fontFamily: 'var(--font-display)', fontSize: 32, fontWeight: 700, color: 'var(--text)' }}>
        {typeof value === 'number' ? value.toLocaleString('en-IN') : value}
      </div>
    </div>
  );
}