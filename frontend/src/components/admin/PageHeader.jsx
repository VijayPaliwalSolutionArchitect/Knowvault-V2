// ============================================================================
// PageHeader.jsx — Consistent heading block for every admin page.
// ============================================================================
// Renders a title, optional right-side actions, and a subtitle — keeps the
// four admin pages visually coherent with minimal repetition.
export default function PageHeader({ title, subtitle, actions }) {
  return (
    <div
      style={{
        display: 'flex',
        flexWrap: 'wrap',
        gap: 14,
        alignItems: 'flex-end',
        justifyContent: 'space-between',
        marginBottom: 8,
      }}
    >
      <div>
        <h1 style={{ fontSize: 26, color: 'var(--text)' }}>{title}</h1>
        {subtitle && (
          <p style={{ color: 'var(--muted)', fontSize: 13.5, marginTop: 6 }}>{subtitle}</p>
        )}
      </div>
      {actions && <div style={{ display: 'flex', gap: 10 }}>{actions}</div>}
    </div>
  );
}