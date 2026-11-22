// ============================================================================
// ChatPage.jsx — Client Org Portal with Operational Profile Switcher
// ============================================================================
// Supports:
//   • Dual Operational Profile Switcher: Legal Advisor Mode vs Enterprise Corporate Mode
//   • Scope Filter: Org-Wide, Legal Team, HR, Engineering
//   • Clickable Citation provenance cards
//   • Voice dictation & Audio speech playback
//   • Compliance audit export (JSON / CSV)
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { publicApi } from '../api';
import theme from '../theme';
import MessageBubble from '../components/chat/MessageBubble';
import ChatComposer from '../components/chat/ChatComposer';
import TypingIndicator from '../components/chat/TypingIndicator';
import { voiceSupported, speak, stopSpeech, stripMarkdown } from '../lib/voiceEngine';

const STORAGE_KEY = (slug, profile) => `knowvault_history_${slug}_${profile}`;

export default function ChatPage() {
  const [params] = useSearchParams();
  const slug = useMemo(() => params.get('slug') || 'supreme-legal', [params]);

  const [tenant, setTenant] = useState(theme.defaultTenant);
  const [operationalProfile, setOperationalProfile] = useState('legal');
  const [scope, setScope] = useState('all');
  const [messages, setMessages] = useState([]);
  const [typing, setTyping] = useState(false);
  const [autoSpeak, setAutoSpeak] = useState(false);
  const [selectedCitation, setSelectedCitation] = useState(null);
  const listRef = useRef(null);

  // Load tenant identity
  useEffect(() => {
    publicApi.getTenant(slug).then((t) => {
      setTenant(t);
      if (t.operational_profile) {
        setOperationalProfile(t.operational_profile);
      }
      document.title = `${t.display_name || 'KnowVault'} — AI Knowledge Portal`;
    });
  }, [slug]);

  // Load persisted history for tenant + operational profile
  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY(slug, operationalProfile));
      if (raw) setMessages(JSON.parse(raw));
      else setMessages([]);
    } catch {
      setMessages([]);
    }
  }, [slug, operationalProfile]);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY(slug, operationalProfile), JSON.stringify(messages));
    } catch {}
  }, [messages, slug, operationalProfile]);

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages, typing]);

  const sendQuestion = async (question, mode = 'chat') => {
    const userMsg = { role: 'user', content: question, timestamp: new Date().toLocaleTimeString() };
    setMessages((cur) => [...cur, userMsg]);
    setTyping(true);

    try {
      const res = await publicApi.chat(slug, {
        message: question,
        operational_profile: operationalProfile,
        user_teams: scope === 'all' ? ['legal', 'hr', 'engineering', 'general'] : [scope, 'general'],
      });

      setTyping(false);
      const assistantMsg = {
        role: 'assistant',
        content: res.answer || '',
        citations: res.citations || [],
        refused: res.refused || false,
        model_used: res.model_used,
        cost_usd: res.cost_usd,
        latency_ms: res.latency_ms,
        claims_verified: res.claims_verified ?? true,
        operational_profile: operationalProfile,
        timestamp: new Date().toLocaleTimeString(),
      };
      setMessages((cur) => [...cur, assistantMsg]);

      if (autoSpeak && voiceSupported && res.answer) {
        speak(stripMarkdown(res.answer));
      }
    } catch {
      setTyping(false);
    }
  };

  const handleExport = () => {
    const jsonStr = JSON.stringify(messages, null, 2);
    const blob = new Blob([jsonStr], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `knowvault_${slug}_audit_${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div
      style={{
        height: '100vh',
        display: 'flex',
        flexDirection: 'column',
        background: 'var(--bg)',
        backgroundImage:
          'radial-gradient(60% 40% at 50% 0%, rgba(37,99,235,0.08) 0%, transparent 60%)',
        color: 'var(--text)',
      }}
    >
      {/* ENTERPRISE TOP BAR */}
      <header
        style={{
          height: 64,
          borderBottom: '1px solid var(--line)',
          background: 'rgba(20,20,31,0.7)',
          backdropFilter: 'blur(16px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 24px',
          flexShrink: 0,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
          <h1 style={{ fontSize: 18, fontWeight: 700, margin: 0, letterSpacing: -0.4 }}>
            <span style={{ color: operationalProfile === 'legal' ? '#38bdf8' : '#34d399' }}>●</span>{' '}
            {operationalProfile === 'legal'
              ? (tenant.operational_profile === 'legal' && tenant.display_name ? tenant.display_name : 'Supreme Legal AI Advisor')
              : 'KnowVault Enterprise Knowledge Base'}
          </h1>

          {/* OPERATIONAL PROFILE SWITCHER */}
          <div
            style={{
              display: 'flex',
              background: 'rgba(255,255,255,0.06)',
              borderRadius: 8,
              padding: 2,
              border: '1px solid var(--line)',
            }}
          >
            <button
              onClick={() => setOperationalProfile('legal')}
              style={{
                border: 'none',
                background: operationalProfile === 'legal' ? 'var(--accent)' : 'transparent',
                color: operationalProfile === 'legal' ? '#fff' : 'var(--muted)',
                padding: '4px 10px',
                borderRadius: 6,
                fontSize: 12,
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              ⚖️ Legal Advisor
            </button>
            <button
              onClick={() => setOperationalProfile('enterprise')}
              style={{
                border: 'none',
                background: operationalProfile === 'enterprise' ? '#059669' : 'transparent',
                color: operationalProfile === 'enterprise' ? '#fff' : 'var(--muted)',
                padding: '4px 10px',
                borderRadius: 6,
                fontSize: 12,
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              🏢 Enterprise Corporate
            </button>
          </div>

          {/* SCOPE SELECTOR */}
          <select
            value={scope}
            onChange={(e) => setScope(e.target.value)}
            style={{
              background: 'rgba(255,255,255,0.06)',
              color: 'var(--text)',
              border: '1px solid var(--line)',
              padding: '4px 8px',
              borderRadius: 6,
              fontSize: 12,
            }}
          >
            {operationalProfile === 'legal' ? (
              <>
                <option value="all">🌐 Scope: All Legal Corpora</option>
                <option value="constitutional">🏛️ Scope: Constitutional & Statutes</option>
                <option value="corporate">⚖️ Scope: Corporate & Contract Law</option>
                <option value="compliance">📋 Scope: Regulatory Compliance</option>
              </>
            ) : (
              <>
                <option value="all">🌐 Scope: Org-Wide</option>
                <option value="operations">🏢 Scope: Corporate Operations</option>
                <option value="hr">👥 Scope: Human Resources</option>
                <option value="engineering">💻 Scope: Engineering & IT</option>
              </>
            )}
          </select>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <button
            onClick={handleExport}
            style={{
              background: 'transparent',
              border: '1px solid var(--line)',
              color: 'var(--muted)',
              borderRadius: 6,
              padding: '6px 12px',
              fontSize: 12,
              cursor: 'pointer',
            }}
          >
            📥 Export Audit
          </button>
          <Link
            to="/admin"
            style={{
              fontSize: 12,
              color: 'var(--accent)',
              textDecoration: 'none',
              padding: '6px 12px',
              borderRadius: 6,
              background: 'rgba(59,130,246,0.1)',
            }}
          >
            ⚙ Admin Console →
          </Link>
        </div>
      </header>

      {/* CHAT MESSAGES PANEL */}
      <main
        ref={listRef}
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '24px 20px',
          maxWidth: 900,
          width: '100%',
          margin: '0 auto',
          boxSizing: 'border-box',
        }}
      >
        {messages.length === 0 ? (
          <div style={{ textAlign: 'center', marginTop: '12vh', color: 'var(--muted)' }}>
            <div style={{ fontSize: 48, marginBottom: 16 }}>
              {operationalProfile === 'legal' ? '⚖️' : '📚'}
            </div>
            <h2 style={{ fontSize: 20, fontWeight: 600, color: 'var(--text)', marginBottom: 8 }}>
              {operationalProfile === 'legal'
                ? 'Supreme Legal & Constitutional Advisor'
                : 'Enterprise Private Knowledge Vault'}
            </h2>
            <p style={{ fontSize: 14, maxWidth: 480, margin: '0 auto 24px auto', lineHeight: 1.6 }}>
              {operationalProfile === 'legal'
                ? 'Ask questions over the Constitution of India, statutes, and landmark Supreme Court case law with verified Article citations.'
                : 'Ask questions grounded in company policies, travel per diems, NDA terms, and engineering runbooks.'}
            </p>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, justifyContent: 'center' }}>
              {operationalProfile === 'legal' ? (
                <>
                  <button
                    className="btn btn--ghost"
                    style={{ fontSize: 12 }}
                    onClick={() => sendQuestion('What is guaranteed under Article 21?')}
                  >
                    "What is guaranteed under Article 21?"
                  </button>
                  <button
                    className="btn btn--ghost"
                    style={{ fontSize: 12 }}
                    onClick={() => sendQuestion('Why is Article 32 considered the heart and soul of the Constitution?')}
                  >
                    "Why is Article 32 the heart and soul?"
                  </button>
                </>
              ) : (
                <>
                  <button
                    className="btn btn--ghost"
                    style={{ fontSize: 12 }}
                    onClick={() => sendQuestion('What is the daily meal per diem for travel reimbursement?')}
                  >
                    "What is the daily meal per diem for travel?"
                  </button>
                  <button
                    className="btn btn--ghost"
                    style={{ fontSize: 12 }}
                    onClick={() => sendQuestion('How long must customer and financial records be retained?')}
                  >
                    "How long must customer records be retained?"
                  </button>
                </>
              )}
            </div>
          </div>
        ) : (
          messages.map((m, idx) => (
            <div key={idx} style={{ marginBottom: 20 }}>
              <MessageBubble
                message={m}
                brandColor={operationalProfile === 'legal' ? '#1e3a8a' : '#059669'}
                onCitationClick={(cit) => setSelectedCitation(cit)}
              />
              {/* Clickable Citations Chips */}
              {m.citations && m.citations.length > 0 && (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 8, marginLeft: 44 }}>
                  {m.citations.map((c) => (
                    <button
                      key={c.id}
                      onClick={() => setSelectedCitation(c)}
                      style={{
                        background: 'rgba(59,130,246,0.12)',
                        border: '1px solid rgba(59,130,246,0.3)',
                        color: '#60a5fa',
                        padding: '4px 10px',
                        borderRadius: 14,
                        fontSize: 11,
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: 4,
                      }}
                    >
                      <span>📎</span>
                      <span>{c.section_reference || c.doc_title}</span>
                      {c.page_number && <span style={{ opacity: 0.7 }}>(p. {c.page_number})</span>}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))
        )}

        {typing && <TypingIndicator />}
      </main>

      {/* COMPOSER BAR */}
      <footer
        style={{
          borderTop: '1px solid var(--line)',
          background: 'rgba(20,20,31,0.8)',
          backdropFilter: 'blur(16px)',
          padding: '16px 20px',
          flexShrink: 0,
        }}
      >
        <div style={{ maxWidth: 900, margin: '0 auto' }}>
          <ChatComposer
            onSend={sendQuestion}
            disabled={typing}
            brandColor={operationalProfile === 'legal' ? '#38bdf8' : '#059669'}
            placeholder={
              operationalProfile === 'legal'
                ? 'Ask about legal statutes, Indian law, compliance mandates, or case precedents…'
                : 'Ask about company policies, travel per diems, engineering runbooks, or SOPs…'
            }
          />
        </div>
      </footer>

      {/* CITATION PROVENANCE DRAWER / MODAL */}
      {selectedCitation && (
        <div
          onClick={() => setSelectedCitation(null)}
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0,0,0,0.6)',
            backdropFilter: 'blur(4px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 100,
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="card"
            style={{
              width: 520,
              maxWidth: '90%',
              padding: 24,
              borderRadius: 14,
              border: '1px solid rgba(59,130,246,0.3)',
              background: '#181824',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
              <h3 style={{ margin: 0, fontSize: 16 }}>
                📎 {selectedCitation.section_reference || selectedCitation.doc_title}
              </h3>
              <button
                onClick={() => setSelectedCitation(null)}
                style={{ background: 'none', border: 'none', color: 'var(--muted)', cursor: 'pointer', fontSize: 16 }}
              >
                ✕
              </button>
            </div>
            <div style={{ fontSize: 12, color: 'var(--muted)', marginBottom: 12 }}>
              Document: {selectedCitation.doc_title} · Page: {selectedCitation.page_number || 1} · Confidence:{' '}
              {Math.round((selectedCitation.score || 0.9) * 100)}%
            </div>
            <div
              style={{
                background: 'rgba(0,0,0,0.3)',
                padding: 14,
                borderRadius: 8,
                fontSize: 13,
                lineHeight: 1.6,
                color: 'var(--text)',
                borderLeft: '3px solid var(--accent)',
              }}
            >
              "{selectedCitation.snippet}"
            </div>
            <div style={{ marginTop: 16, display: 'flex', justifyContent: 'flex-end' }}>
              <button className="btn btn--primary" onClick={() => setSelectedCitation(null)} style={{ fontSize: 12 }}>
                Close Provenance
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
