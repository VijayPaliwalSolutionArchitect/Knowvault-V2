// ============================================================================
// MessageBubble.jsx — Renders a single chat message (user or assistant).
// ============================================================================
// Responsibilities:
//   - User messages sit right-aligned in a brand-tinted bubble.
//   - Assistant messages sit left with the brand avatar, and assemble the full
//     RAG payload: markdown body, structured `points[]`, citation chips, the
//     optional `gap` callout, and (in legal mode) the disclaimer line.
// react-markdown renders the body text safely (no dangerouslySetInnerHTML).
import ReactMarkdown from 'react-markdown';
import CitationBlock from './CitationChips';

const avatar = '⚖';

export default function MessageBubble({ msg, brandColor = '#7c3aed' }) {
  const isUser = msg.role === 'user';

  // A gracefully-missing answer (e.g. backend offline) shows a placeholder.
  if (!isUser && msg.content === '' && msg.error) {
    return (
      <div className="assistant-row" style={{ display: 'flex', gap: 12, maxWidth: 760, marginInline: 'auto' }}>
        <BrandAvatar brandColor={brandColor} />
        <div style={{ fontSize: 13.5, color: 'var(--muted)', paddingTop: 6 }}>{msg.error}</div>
      </div>
    );
  }

  return (
    <div
      className="assistant-row"
      style={{
        display: 'flex',
        gap: 12,
        maxWidth: 760,
        marginInline: 'auto',
        width: '100%',
        flexDirection: isUser ? 'row-reverse' : 'row',
      }}
    >
      {/* Avatar only for the assistant (mirrors a human legal advisor). */}
      {!isUser && <BrandAvatar brandColor={brandColor} />}

      <div style={{ maxWidth: '100%', flex: 1, minWidth: 0 }}>
        {/* Bubble */}
        <div
          style={{
            padding: isUser ? '12px 18px' : '16px 20px',
            borderRadius: isUser ? '18px 18px 4px 18px' : '18px 18px 18px 4px',
            background: isUser
              ? `linear-gradient(135deg, ${brandColor}, rgba(109,40,217,0.9))`
              : 'linear-gradient(165deg, rgba(255,255,255,0.06), rgba(255,255,255,0.02))',
            border: isUser ? 'none' : '1px solid var(--line)',
            boxShadow: isUser ? '0 8px 24px -10px rgba(124,58,237,0.5)' : 'var(--shadow-card)',
            fontSize: 14.5,
            lineHeight: 1.68,
            color: 'var(--text)',
            wordBreak: 'break-word',
          }}
        >
          {!isUser ? (
            <AssistantContent msg={msg} brandColor={brandColor} />
          ) : (
            <span>{msg.content}</span>
          )}
        </div>
      </div>
    </div>
  );
}

// Brand avatar circle reused by both the header and message rows.
export function BrandAvatar({ brandColor = '#7c3aed', size = 38 }) {
  return (
    <div
      style={{
        width: size,
        height: size,
        borderRadius: 13,
        flexShrink: 0,
        display: 'grid',
        placeItems: 'center',
        fontFamily: 'var(--font-display)',
        fontWeight: 600,
        fontSize: size * 0.5,
        color: '#fff',
        background: `linear-gradient(135deg, ${brandColor}, #4c1d95)`,
        boxShadow: '0 6px 18px -6px rgba(124,58,237,0.7)',
      }}
    >
      {avatar}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Assistant payload assembly: markdown + points + citations + gap + disclaimer.
// ---------------------------------------------------------------------------
function AssistantContent({ msg, brandColor }) {
  const { points = [], citations = [], legal_mode = false, gap = null } = msg;

  return (
    <div>
      {/* Markdown body with tasteful inline rendering */}
      <ReactMarkdown
        components={{
          p: ({ children }) => <p style={{ margin: '0 0 10px' }}>{children}</p>,
          strong: ({ children }) => (
            <strong style={{ color: 'var(--brand-soft)', fontWeight: 700 }}>{children}</strong>
          ),
          ul: ({ children }) => (
            <ul style={{ margin: '0 0 10px', paddingLeft: 20 }}>{children}</ul>
          ),
        }}
      >
        {msg.content}
      </ReactMarkdown>

      {/* Structured bullet points (from backend `points[]`) as a styled list */}
      {Array.isArray(points) && points.length > 0 && (
        <div style={{ marginTop: 10 }}>
          {points.map((p, i) => (
            <div
              key={i}
              style={{
                display: 'flex',
                gap: 10,
                alignItems: 'flex-start',
                padding: '7px 0',
              }}
            >
              <span
                style={{
                  width: 6,
                  height: 6,
                  borderRadius: '50%',
                  background: brandColor,
                  marginTop: 7,
                  flexShrink: 0,
                  boxShadow: `0 0 8px ${brandColor}66`,
                }}
              />
              <span style={{ fontSize: 14, color: 'var(--text)' }}>{p}</span>
            </div>
          ))}
        </div>
      )}

      {/* Citations */}
      <CitationBlock citations={citations} forced={legal_mode} />

      {/* Gap callout: what the model could NOT ground. */}
      {gap && (
        <div
          style={{
            marginTop: 16,
            padding: '12px 15px',
            borderRadius: 12,
            border: '1px solid rgba(251,191,36,0.3)',
            background: 'rgba(251,191,36,0.08)',
            fontSize: 13,
            color: 'var(--text)',
            lineHeight: 1.6,
          }}
        >
          <span style={{ color: 'var(--warning)', fontWeight: 700 }}>Gap identified</span> — {gap}
        </div>
      )}

      {/* Legal disclaimer — shown in legal mode (or always for grounded answers). */}
      {(legal_mode) && (
        <div
          style={{
            marginTop: 16,
            paddingTop: 12,
            borderTop: '1px solid var(--line)',
            fontSize: 11.5,
            color: 'var(--faint)',
            lineHeight: 1.55,
          }}
        >
          ⚖ This information is provided for general guidance only and does not
          constitute legal advice. Always consult a qualified advocate before acting.
        </div>
      )}
    </div>
  );
}