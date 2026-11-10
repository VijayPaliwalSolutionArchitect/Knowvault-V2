// ============================================================================
// CitationChips.jsx — Renders the rich legal citation cards under an answer.
// ============================================================================
// Backend returns citation objects like:
//   { title, url, legal_citation, legal_type, snippet }
// Each becomes a clickable pill that opens the source in a new tab. When
// an answer is missing citations but `legal_mode` is active (or citation_forced
// is on), we show a "no citations found" notice — honest legal UX.
import { useState } from 'react';

export default function CitationChips({ citations = [], forced = false }) {
  const [expanded, setExpanded] = useState(null);
  const list = Array.isArray(citations) ? citations : [];

  // Nothing to show and not forced -> render nothing at all.
  if (list.length === 0 && !forced) return null;

  return (
    <div style={{ marginTop: 16 }}>
      {/* Section label */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          fontSize: 11.5,
          fontWeight: 700,
          letterSpacing: '.06em',
          textTransform: 'uppercase',
          color: 'var(--muted)',
          marginBottom: 10,
        }}
      >
        <span style={{ width: 18, height: 18, display: 'grid', placeItems: 'center' }}>
          ⚖
        </span>
        Legal Sources
        <span style={{ flex: 1, height: 1, background: 'var(--line)' }} />
      </div>

      {list.length === 0 ? (
        <div
          style={{
            fontSize: 13,
            color: 'var(--muted)',
            padding: '10px 14px',
            borderRadius: 12,
            border: '1px dashed var(--line-strong)',
            background: 'rgba(251,191,36,0.05)',
          }}
        >
          <span style={{ color: 'var(--warning)', fontWeight: 600 }}>Note:</span> No
          retrievable citations were grounded for this answer. Please verify against
          primary sources.
        </div>
      ) : (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
          {list.map((c, i) => {
            const isOpen = expanded === i;
            return (
              <a
                key={i}
                href={c.url || '#'}
                target={c.url ? '_blank' : undefined}
                rel="noreferrer"
                className="glass"
                onClick={isOpen && !c.url ? (e) => { e.preventDefault(); setExpanded(null); } : undefined}
                style={{
                  textDecoration: 'none',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                  padding: '9px 14px',
                  borderRadius: 999,
                  fontSize: 12.5,
                  color: 'var(--brand-soft)',
                  border: '1px solid rgba(124,58,237,0.3)',
                  background: 'linear-gradient(160deg, rgba(124,58,237,0.14), rgba(124,58,237,0.03))',
                  transition: 'transform .15s ease, filter .2s ease',
                  cursor: c.url ? 'pointer' : 'default',
                }}
                onMouseEnter={(e) => (e.currentTarget.style.transform = 'translateY(-1px)')}
                onMouseLeave={(e) => (e.currentTarget.style.transform = 'translateY(0)')}
              >
                {/* legal_type badge when present */}
                {c.legal_type && (
                  <span
                    style={{
                      fontSize: 9.5,
                      fontWeight: 700,
                      letterSpacing: '.04em',
                      padding: '2px 7px',
                      borderRadius: 999,
                      background: 'rgba(124,58,237,0.25)',
                      color: '#c4b5fd',
                      textTransform: 'uppercase',
                    }}
                  >
                    {c.legal_type}
                  </span>
                )}
                <span style={{ fontWeight: 600 }}>{c.title || c.legal_citation || `Source ${i + 1}`}</span>
                {/* snippet toggle */}
                {c.snippet && (
                  <button
                    onClick={(e) => { e.preventDefault(); e.stopPropagation(); setExpanded(isOpen ? null : i); }}
                    style={{
                      background: 'transparent',
                      border: 'none',
                      color: 'var(--muted)',
                      cursor: 'pointer',
                      fontSize: 11,
                      fontWeight: 600,
                      padding: 0,
                    }}
                  >
                    {isOpen ? 'hide' : 'preview'} ▾
                  </button>
                )}
              </a>
            );
          })}
        </div>
      )}

      {/* Expanded snippet card */}
      {expanded !== null && list[expanded]?.snippet && (
        <div
          className="animate-in"
          style={{
            marginTop: 10,
            padding: '12px 15px',
            borderRadius: 12,
            border: '1px solid var(--line-strong)',
            background: 'rgba(255,255,255,0.03)',
            fontSize: 13,
            lineHeight: 1.6,
            color: 'var(--muted)',
          }}
        >
          <span style={{ color: 'var(--brand-soft)', fontWeight: 600 }}>{list[expanded].legal_citation}</span> —{' '}
          {list[expanded].snippet}
        </div>
      )}
    </div>
  );
}