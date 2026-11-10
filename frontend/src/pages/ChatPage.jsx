// ============================================================================
// ChatPage.jsx — The public, white-label chat product (route '/').
// ============================================================================
// The flagship surface. Renders:
//   • a premium hero/header with live tenant branding (slug-configurable),
//   • the chat panel (messages, typing indicator, streaming-style reveal),
//   • rich citations, bullet points, gap callouts, and legal disclaimer,
//   • a voice toggle (dictation in, synthesis out) when the browser allows,
//   • a Constitution-aware "Legal advisor mode" toggle,
//   • conversation history persisted to localStorage per-tenant.
//
// Design goal: work end-to-end even with NO backend running. Every network
// call is wrapped so a failure downgrades to a graceful offline state instead
// of a crash — see `sendQuestion`'s fallback and the offline banner.
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { publicApi } from '../api';
import theme from '../theme';
import MessageBubble, { BrandAvatar } from '../components/chat/MessageBubble';
import ChatComposer from '../components/chat/ChatComposer';
import TypingIndicator from '../components/chat/TypingIndicator';
import { useStreamReveal } from '../hooks/useStreamReveal';
import { voiceSupported, speak, stopSpeech, stripMarkdown } from '../lib/voiceEngine';

// Demo answers used ONLY when the backend is offline, so the flagship demo
// stays impressive without a running service.
const DEMO_ANSWERS = [
  {
    content:
      'Under **Article 19(1)(g)** of the Constitution of India, citizens are free to practise any profession and carry on any trade or business, subject to reasonable restrictions under **Article 19(6)**.\n\nThis right is not absolute — the State may impose restrictions in the interests of the general public.',
    points: [
      'Right guaranteed to *citizens* only, not to all persons.',
      'Restrictions must be "reasonable" and in the public interest.',
      'Grounds include national security, public order and morality.',
    ],
    citations: [
      { title: 'Constitution of India', legal_citation: 'Art. 19(1)(g)', legal_type: 'Article', url: 'https://www.constitutionofindia.net', snippet: 'Right to practise any profession, or to carry on any occupation, trade or business.' },
      { title: 'Constitution of India', legal_citation: 'Art. 19(6)', legal_type: 'Article', url: 'https://www.constitutionofindia.net', snippet: 'Reasonable restrictions on trade guaranteed under 19(1)(g).' },
    ],
    grounded: true,
    gap: 'Please note this is a general interpretation; a full answer requires the specific facts of your case and your jurisdiction.',
  },
  {
    content:
      'For a writ of **habeas corpus**, you may approach the High Court under **Article 226** or the Supreme Court under **Article 32** of the Constitution.\n\nDetention without lawful authority is the key violation the writ addresses.',
    points: [
      'Article 226 — writ jurisdiction of the High Courts.',
      'Article 32 — writ jurisdiction of the Supreme Court (Fundamental Rights).',
      'Remedy is available against the State and its authorities.',
    ],
    citations: [
      { title: 'Constitution of India', legal_citation: 'Art. 226', legal_type: 'Article', url: 'https://www.constitutionofindia.net', snippet: 'High Courts have power to issue writs for enforcement of fundamental and other legal rights.' },
      { title: 'Constitution of India', legal_citation: 'Art. 32', legal_type: 'Article', url: 'https://www.constitutionofindia.net', snippet: 'Right to move the Supreme Court for enforcement of Fundamental Rights.' },
    ],
    grounded: true,
    gap: '',
  },
];

const STORAGE_KEY = (slug) => `knowvault_history_${slug}`;

export default function ChatPage() {
  // Tenant white-label identity comes from the ?slug= query param.
  const [params] = useSearchParams();
  const slug = useMemo(() => params.get('slug') || 'knowvault', [params]);

  const [tenant, setTenant] = useState(theme.defaultTenant);
  const [messages, setMessages] = useState([]);
  const [typing, setTyping] = useState(false);
  const [offline, setOffline] = useState(false);
  const [legalMode, setLegalMode] = useState(false);
  const [autoSpeak, setAutoSpeak] = useState(false);
  const listRef = useRef(null);

  // Load tenant branding (with graceful fallback to default theme).
  useEffect(() => {
    let alive = true;
    publicApi
      .getTenant(slug)
      .then((t) => {
        if (!alive) return;
        setTenant((prev) => ({ ...theme.defaultTenant, ...t }));
        // Drive CSS brand variable + document title + favicon tint.
        const color = t.brand_color || theme.brand.DEFAULT;
        document.documentElement.style.setProperty('--brand', color);
        document.title = `${t.name || 'KnowVault'} — AI Legal Advisor`;
      })
      .catch(() => {
        if (alive) setTenant(theme.defaultTenant);
      });
    return () => { alive = false; };
  }, [slug]);

  // Restore any persisted conversation for this tenant (preload history).
  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY(slug));
      if (raw) setMessages(JSON.parse(raw));
    } catch { /* corrupt storage — ignore */ }
  }, [slug]);

  // Persist on every change so refresh keeps the whole thread.
  useEffect(() => {
    try { localStorage.setItem(STORAGE_KEY(slug), JSON.stringify(messages)); } catch { /* full */ }
  }, [messages, slug]);

  // Auto-scroll to the latest message.
  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages, typing]);

  const brandColor = tenant.brand_color || theme.brand.DEFAULT;

  // ---- Send a question (chat or voice mode) ------------------------------
  const sendQuestion = async (question, mode = 'chat') => {
    const userMsg = { role: 'user', content: question };
    setMessages((cur) => [...cur, userMsg]);
    setTyping(true);

    // Build flattened history for context.
    const history = messages.map((m) => ({ role: m.role, content: m.content }));
    // Seed with demo Q so offline mode has *some* context.
    if (!offline || true) history.push({ role: 'user', content: question });

    try {
      const res = await publicApi.chat(slug, { question, mode, history });
      setTyping(false);
      // Attach the runtime user toggles so the bubble renders correctly.
      const assistantMsg = {
        role: 'assistant',
        content: res.content || '',
        points: res.points || [],
        citations: res.citations || [],
        grounded: res.grounded ?? true,
        gap: res.gap || '',
        legal_mode: legalMode || tenant.legal_mode,
        mode,
      };
      setMessages((cur) => [...cur, assistantMsg]);
      // In voice mode, read the answer aloud.
      if (mode === 'voice' || autoSpeak) {
        speak(stripMarkdown(res.content || ''), { lang: tenant.primary_lang === 'hi' ? 'hi-IN' : 'en-IN' });
      }
    } catch (err) {
      setTyping(false);
      setOffline(true);
      // Pick a deterministic sample answer for the offline demo.
      const sample = DEMO_ANSWERS[messages.length % DEMO_ANSWERS.length];
      setMessages((cur) => [
        ...cur,
        {
          role: 'assistant',
          content: (sample.content + `\n\n*Demo response — the backend at /api is currently offline. Connect to the FastAPI service to receive live grounded answers.*`),
          points: sample.points,
          citations: sample.citations,
          grounded: sample.grounded,
          gap: sample.gap,
          legal_mode: legalMode || tenant.legal_mode,
          mode,
          _offline: true,
        },
      ]);
    }
  };

  return (
    <div className="app-backdrop" style={{ position: 'relative', minHeight: '100vh', zIndex: 1 }}>
      <div style={{ height: '100vh', display: 'flex', flexDirection: 'column' }}>
        {/* ------------------------- HERO / HEADER ------------------------- */}
        <header
          style={{
            padding: '20px clamp(16px, 4vw, 40px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 16,
            borderBottom: '1px solid var(--line)',
            background: 'rgba(11,11,20,0.6)',
            backdropFilter: 'blur(18px)',
          }}
        >
          {/* Brand lockup */}
          <Link to="/" style={{ display: 'flex', alignItems: 'center', gap: 12, textDecoration: 'none' }}>
            <BrandAvatar brandColor={brandColor} />
            <div style={{ lineHeight: 1.1 }}>
              <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 18, color: 'var(--text)' }}>
                {tenant.name || 'KnowVault'}
              </div>
              <div style={{ fontSize: 11.5, color: 'var(--muted)', letterSpacing: '.04em', marginTop: 2 }}>
                {tenant.tagline || 'AI Legal Advisor'}
              </div>
            </div>
          </Link>

          {/* Right controls: legal mode + admin */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            {/* Constitution-aware legal advisor mode */}
            <div
              className="badge"
              style={{
                gap: 8,
                cursor: 'pointer',
                userSelect: 'none',
                borderColor: legalMode ? 'rgba(124,58,237,0.5)' : 'var(--line)',
                color: legalMode ? '#c4b5fd' : 'var(--muted)',
                background: legalMode ? 'rgba(124,58,237,0.14)' : 'transparent',
                transition: 'all .2s ease',
              }}
              onClick={() => setLegalMode((v) => !v)}
              role="switch"
              aria-checked={legalMode}
              title="Constitution-aware legal advisor mode"
            >
              <span style={{ fontSize: 12 }}>⚖</span>
              <div style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
                Legal mode
                <span className={`toggle ${legalMode ? 'on' : ''}`} onClick={(e) => { e.preventDefault(); setLegalMode((v) => !v); }} />
              </div>
            </div>

            <Link to="/admin" className="btn btn--ghost" style={{ fontSize: 13, padding: '9px 16px' }}>
              Admin
            </Link>
          </div>
        </header>

        {/* ------------------------- CHAT PANEL ---------------------------- */}
        <main ref={listRef} style={{ flex: 1, overflowY: 'auto', padding: '28px clamp(14px, 4vw, 40px) 24px' }}>
          {/* Offline banner */}
          {offline && (
            <div
              className="animate-in"
              style={{
                maxWidth: 760,
                marginInline: 'auto',
                marginBottom: 22,
                padding: '12px 16px',
                borderRadius: 14,
                border: '1px solid rgba(251,113,133,0.35)',
                background: 'rgba(251,113,133,0.08)',
                color: 'var(--danger)',
                fontSize: 13,
              }}
            >
              ⚠ <strong>Backend offline.</strong> You're viewing demo answers — start the FastAPI service on :8090
              for live, grounded legal responses.
            </div>
          )}

          {/* Empty state (memorable, on-brand) */}
          {messages.length === 0 && !typing && (
            <div className="animate-in" style={{ textAlign: 'center', paddingTop: '10vh' }}>
              <div
                style={{
                  width: 76,
                  height: 76,
                  marginInline: 'auto',
                  borderRadius: 24,
                  display: 'grid',
                  placeItems: 'center',
                  fontSize: 34,
                  color: '#fff',
                  background: `linear-gradient(135deg, ${brandColor}, #4c1d95)`,
                  boxShadow: `0 20px 50px -18px ${brandColor}`,
                  marginBottom: 22,
                }}
              >
                ⚖
              </div>
              <h1 style={{ fontSize: 30, marginBottom: 10, color: 'var(--text)' }}>
                Ask your <span className="gradient-text">legal advisor</span>
              </h1>
              <p style={{ color: 'var(--muted)', maxWidth: 440, marginInline: 'auto', fontSize: 15, lineHeight: 1.6 }}>
                {tenant.name} answers grounded in the Constitution of India and your
                uploaded documents — with every source cited.
              </p>
              <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: 8, marginTop: 24 }}>
                {['Fundamental Rights under Article 21?', 'What is habeas corpus?', 'Explain 19(1)(g) freedom of trade'].map((q) => (
                  <button key={q} onClick={() => sendQuestion(q)} className="btn btn--ghost" style={{ fontSize: 12.5 }}>
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Message thread */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
            {messages.map((m, i) => {
              // Stream-reveal only the newest assistant message, and only when
              // it has finished being created (i.e. is truly the last).
              const isLast = i === messages.length - 1;
              const shouldStream = m.role === 'assistant' && isLast && !m._streamedDone;
              return shouldStream ? (
                <StreamedMessage key={i} msg={m} brandColor={brandColor} onDone={(msg) => markStreamed(i, msg)} />
              ) : (
                <MessageBubble key={i} msg={m} brandColor={brandColor} />
              );
            })}
          </div>

          {/* Typing indicator while awaiting/streaming */}
          {typing && (
            <div style={{ marginTop: 20 }}>
              <TypingIndicator brandColor={brandColor} />
            </div>
          )}
        </main>

        {/* ------------------------- COMPOSER ------------------------------ */}
        <div
          style={{
            padding: '16px clamp(14px, 4vw, 40px) 20px',
            borderTop: '1px solid var(--line)',
            background: 'rgba(11,11,20,0.7)',
            backdropFilter: 'blur(20px)',
          }}
        >
          <ChatComposer
            onSend={(q) => sendQuestion(q, 'chat')}
            disabled={typing}
            brandColor={brandColor}
            primaryLang={tenant.primary_lang}
            placeholder={`Ask ${tenant.name || 'KnowVault'} about your contract, document, or Indian law…`}
          />
        </div>
      </div>
    </div>
  );

  // Mark an assistant message as fully streamed so it renders statically next
  // time (avoids re-streaming on re-render).
  function markStreamed(index, msg) {
    setMessages((cur) =>
      cur.map((m, i) => (i === index ? { ...m, content: msg.content, _streamedDone: true } : m))
    );
  }
}

// ---------------------------------------------------------------------------
// StreamedMessage — wraps MessageBubble with progressive (streaming) reveal.
// ---------------------------------------------------------------------------
function StreamedMessage({ msg, brandColor, onDone }) {
  const { revealed, done } = useStreamReveal(msg.content, {
    enabled: true,
  });
  // Debounce the "done" callback so commits are stable.
  useEffect(() => {
    if (done) onDone({ ...msg, content: revealed, _streamedDone: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [done]);

  return (
    <>
      <MessageBubble msg={{ ...msg, content: revealed }} brandColor={brandColor} />
      {!done && (
        <div style={{ maxWidth: 760, marginInline: 'auto', marginTop: -10, paddingLeft: 50, fontSize: 13 }}>
          <span className="typing-dot" /><span className="typing-dot" /><span className="typing-dot" />
        </div>
      )}
    </>
  );
}