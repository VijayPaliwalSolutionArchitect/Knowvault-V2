// ============================================================================
// ChatComposer.jsx — The bottom input bar (text + mic + send).
// ============================================================================
// Contains the three core affordances of the whisky-legal product:
//   1. A VOICE toggle (microphone) that flips the input into dictation mode.
//   2. A multi-line text field (Enter = send, Shift+Enter = newline).
//   3. A send button that flushes the current transcript/question to the API.
// When voice is armed, the Web Speech engine listens; a live "listening"
// indicator pulses and the recognised transcript lands in the input box.
import { useEffect, useRef, useState } from 'react';
import { voiceSupported, startListening, stopListening } from '../../lib/voiceEngine';

export default function ChatComposer({
  onSend,
  onTyping,
  disabled,
  brandColor = '#7c3aed',
  primaryLang = 'en-IN',
  placeholder = 'Ask about your documents, contracts, or Indian law…',
}) {
  const [text, setText] = useState('');
  const [voiceOn, setVoiceOn] = useState(false);
  const [listening, setListening] = useState(false);
  const textRef = useRef(null);

  // Auto-grow the textarea as lines stack up.
  useEffect(() => {
    const el = textRef.current;
    if (el) {
      el.style.height = 'auto';
      el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
    }
  }, [text]);

  // Cleanup any live recognition on unmount.
  useEffect(() => () => stopListening(), []);

  // ---- Voice toggle -------------------------------------------------------
  const toggleVoice = () => {
    if (!voiceSupported) {
      alert('Voice input (Web Speech API) is not supported in this browser. Try Chrome or Edge.');
      return;
    }
    const next = !voiceOn;
    setVoiceOn(next);
    if (next) beginListening();
    else stopListening();
  };

  const beginListening = () => {
    setListening(true);
    // Speak instruct the user we are listening.
    startListening({
      lang: primaryLang === 'hi' ? 'hi-IN' : 'en-IN',
      onResult: (transcript) => {
        // Merge onto any existing text rather than replacing typed work.
        setText((cur) => (cur ? cur + ' ' + transcript : transcript));
        setListening(false);
        onTyping?.(true);
      },
      onError: (msg) => {
        if (msg) window.dispatchEvent(new CustomEvent('kv:toast', { detail: { kind: 'error', message: `Voice error: ${msg}` } }));
        setListening(false);
      },
      onEnd: () => setListening(false),
    });
  };

  // ---- Send ---------------------------------------------------------------
  const submit = () => {
    const q = text.trim();
    if (!q || disabled) return;
    stopListening();
    setText('');
    setVoiceOn(false);
    onSend(q);
  };

  return (
    <div style={{ maxWidth: 800, marginInline: 'auto', width: '100%' }}>
      {/* Listening indicator (overlay when voice is active) */}
      {listening && (
        <div
          className="animate-in"
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 12,
            marginBottom: 10,
            padding: '10px 16px',
            borderRadius: 14,
            border: '1px solid rgba(237,233,254,0.25)',
            background: 'linear-gradient(160deg, rgba(124,58,237,0.18), rgba(124,58,237,0.05))',
          }}
        >
          <span className="pulse-mic" style={{ width: 24 }} />
          <span style={{ fontSize: 13.5, color: 'var(--text)' }}>
            Listening… speak now ({primaryLang === 'hi' ? 'हिंदी' : 'English'})
          </span>
          <button
            onClick={() => { stopListening(); setListening(false); }}
            style={{ marginLeft: 'auto', background: 'transparent', border: 'none', color: 'var(--muted)', cursor: 'pointer', fontWeight: 600, fontSize: 12 }}
          >
            cancel
          </button>
        </div>
      )}

      {/* Input surface */}
      <div
        className="glass"
        style={{
          display: 'flex',
          alignItems: 'flex-end',
          gap: 10,
          padding: '10px 10px 10px 18px',
          borderRadius: 24,
          transition: 'border-color .2s ease, box-shadow .3s ease',
          borderColor: voiceOn ? brandColor : undefined,
          boxShadow: voiceOn ? `0 0 0 1px ${brandColor}55, var(--shadow-panel)` : undefined,
        }}
      >
        {/* Mic / voice toggle */}
        <button
          onClick={toggleVoice}
          title={voiceOn ? 'Turn voice off' : 'Talk to the advisor'}
          aria-label="Toggle voice input"
          style={{
            width: 42,
            height: 42,
            borderRadius: '50%',
            flexShrink: 0,
            cursor: 'pointer',
            display: 'grid',
            placeItems: 'center',
            fontSize: 17,
            border: '1px solid var(--line-strong)',
            background: voiceOn ? brandColor : 'rgba(255,255,255,0.04)',
            color: voiceOn ? '#fff' : 'var(--muted)',
            transition: 'all .2s ease',
            transform: listening ? 'scale(1.08)' : 'scale(1)',
            marginBottom: 8,
          }}
        >
          {listening ? <PulsingMic /> : <MicIcon on={voiceOn} />}
        </button>

        {/* Text input */}
        <textarea
          ref={textRef}
          rows={1}
          value={text}
          placeholder={voiceOn ? 'Click and speak, or type…' : placeholder}
          onChange={(e) => { setText(e.target.value); onTyping(false); }}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit(); }
          }}
          style={{
            flex: 1,
            background: 'transparent',
            border: 'none',
            outline: 'none',
            resize: 'none',
            color: 'var(--text)',
            fontFamily: 'var(--font-body)',
            fontSize: 15,
            padding: '12px 4px',
            maxHeight: 160,
            lineHeight: 1.5,
          }}
        />

        {/* Send button */}
        <button
          onClick={submit}
          disabled={disabled || !text.trim()}
          aria-label="Send message"
          style={{
            width: 42,
            height: 42,
            borderRadius: '50%',
            flexShrink: 0,
            cursor: 'pointer',
            display: 'grid',
            placeItems: 'center',
            fontSize: 16,
            border: 'none',
            color: '#fff',
            background: disabled ? 'var(--faint)' : `linear-gradient(135deg, ${brandColor}, #6d28d9)`,
            boxShadow: !disabled ? `0 6px 16px -6px ${brandColor}` : 'none',
            transition: 'all .2s ease',
            transform: !disabled ? 'translateY(0)' : undefined,
            marginBottom: 8,
          }}
        >
          ➤
        </button>
      </div>

      {/* Utility text */}
      <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 10, fontSize: 11.5, color: 'var(--faint)', paddingInline: 8 }}>
        <span>Enter to send · Shift+Enter for a new line</span>
        <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <span style={{ width: 7, height: 7, borderRadius: '50%', background: voiceSupported ? 'var(--success)' : 'var(--danger)' }} />
          {voiceSupported ? 'Voice ready' : 'Voice unavailable'}
        </span>
      </div>
    </div>
  );
}

// Small stateless mic glyphs.
function MicIcon({ on = false }) {
  return <span style={{ opacity: on ? 1 : 0.7 }}>🎙</span>;
}
function PulsingMic() {
  return <span style={{ animation: 'blink 1s infinite' }}>🎙</span>;
}