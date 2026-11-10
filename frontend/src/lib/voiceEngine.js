// ============================================================================
// voiceEngine.js — Browser voice primitives (Web Speech API).
// ============================================================================
// Encapsulates ALL speech recognition + synthesis behind a tiny promise/event
// facade so the chat UI deals in business concepts ("start listening",
// "onResult", "speak") instead of browser API noise.
//
// Compatibility:
//   - SpeechRecognition (webkit prefixed on Chromium/Edge) drives the mic.
//   - speechSynthesis drives TTS with an en-IN preference for Indian legal
//     phrasing; we filter the populated voices list and fall back gracefully.
//
// It's fully feature-detected: if the browser lacks speech support the
// engine reports `supported:false` and the UI simply hides the mic affordances.
const SpeechRecognition =
  typeof window !== 'undefined' &&
  (window.SpeechRecognition || window.webkitSpeechRecognition);

export const voiceSupported = Boolean(SpeechRecognition && 'speechSynthesis' in window);

let recognition = null;

// ---------------------------------------------------------------------------
// Recognition (mic -> text)
// ---------------------------------------------------------------------------
export function startListening({ lang = 'en-IN', onResult, onError, onEnd } = {}) {
  // Guard in case the API disappears mid-session.
  if (!voiceSupported || !SpeechRecognition) {
    onError?.('Speech recognition not supported in this browser');
    return;
  }

  // Recreate on every start to avoid Chromium's "already started" terminal
  // state; recognition objects are single-use in practice.
  recognition = new SpeechRecognition();
  recognition.lang = lang;
  recognition.interimResults = false; // final only — cleaner transcript
  recognition.maxAlternatives = 1;
  recognition.continuous = false;

  recognition.onresult = (ev) => {
    const transcript = Array.from(ev.results)
      .map((r) => r[0].transcript)
      .join(' ')
      .trim();
    if (transcript) onResult?.(transcript);
  };

  recognition.onerror = (ev) => {
    // 'no-speech' is routine — treat as silent stop, not a hard failure.
    onError?.(ev.error === 'no-speech' ? null : ev.error);
  };

  recognition.onend = () => onEnd?.();

  try {
    recognition.start();
  } catch (e) {
    onError?.(e.message);
  }
}

export function stopListening() {
  try { recognition?.stop(); } catch (_) { /* noop */ }
}

// ---------------------------------------------------------------------------
// Synthesis (text -> speech), with an Indian-English voice preference.
// ---------------------------------------------------------------------------
let cachedVoices = [];
function loadVoices() {
  if (typeof speechSynthesis === 'undefined') return;
  cachedVoices = speechSynthesis.getVoices() || [];
}
if (typeof window !== 'undefined' && typeof speechSynthesis !== 'undefined') {
  loadVoices();
  // Voices load asynchronously in Chromium — subscribe for the pop event.
  speechSynthesis.onvoiceschanged = loadVoices;
}

export function getIndianVoice() {
  // Prefer en-IN explicitly, then any en (Indian/UK/US), else apply default.
  return (
    cachedVoices.find((v) => v.lang === 'en-IN' && /female|google/i.test(v.name)) ||
    cachedVoices.find((v) => v.lang === 'en-IN') ||
    cachedVoices.find((v) => v.lang && v.lang.toLowerCase().startsWith('en-in')) ||
    cachedVoices.find((v) => v.lang && v.lang.toLowerCase().startsWith('en-gb')) ||
    null
  );
}

let utteranceCache = null;
export function speak(text, { lang = 'en-IN', rate = 1, onEnd } = {}) {
  if (typeof speechSynthesis === 'undefined' || !text) return;
  // Cancel any in-flight read so a new answer interrupts cleanly.
  speechSynthesis.cancel();

  const u = new SpeechSynthesisUtterance(text);
  const voice = getIndianVoice();
  if (voice) u.voice = voice;
  u.lang = voice?.lang || lang;
  u.rate = rate;
  u.pitch = 1;
  if (onEnd) u.onend = onEnd;
  utteranceCache = u;
  speechSynthesis.speak(u);
}

export function stopSpeech() {
  if (typeof speechSynthesis !== 'undefined') speechSynthesis.cancel();
  utteranceCache = null;
}

// Plain-text extraction for TTS so we never read markdown/citation boilerplate.
export function stripMarkdown(md = '') {
  return md
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/[\`*_#>\[\]|()]/g, ' ')
    .replace(/\[(.*?)\]\(.*?\)/g, '$1')
    .replace(/\s+/g, ' ')
    .trim();
}