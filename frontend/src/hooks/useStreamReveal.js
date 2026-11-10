// ============================================================================
// useStreamReveal.js — Simulated streaming reveal for assistant answers.
// ============================================================================
// The backend in this demo phase returns whole answers at once; to give the
// flagship demo the "live drafting" feel of a real streaming client, this hook
// reveals the text progressively (a token at a time) and reports progress back
// to the caller so the UI can show a "…" cursor and stop showing the typing
// indicator once reveal completes. Cancellable via the `/cancel` token.
import { useEffect, useRef, useState } from 'react';

const DEFAULT_CHARS_PER_TICK = 3; // crude token rate — smooth on most GPUs
const DEFAULT_TICK_MS = 14; // ~15ms frame budget

export function useStreamReveal(fullText, { enabled = true, onProgression } = {}) {
  const [revealed, setRevealed] = useState('');
  const tickRef = useRef(null);
  // Guard against stale closures when fullText changes mid-reveal.
  const doneRef = useRef(false);

  useEffect(() => {
    if (!enabled || !fullText) {
      setRevealed(fullText || '');
      return;
    }
    // Reset state whenever the target text changes.
    doneRef.current = false;
    let index = 0;
    setRevealed('');

    tickRef.current = setInterval(() => {
      // Advance and reveal one chunk.
      setRevealed((prev) => {
        const next = fullText.slice(0, index + DEFAULT_CHARS_PER_TICK);
        index += DEFAULT_CHARS_PER_TICK;
        onProgression?.(next.length / fullText.length);
        if (index >= fullText.length) {
          clearInterval(tickRef.current);
          doneRef.current = true;
          return fullText;
        }
        return next;
      });
    }, DEFAULT_TICK_MS);

    return () => clearInterval(tickRef.current);
    // Re-run only when the target text identity changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fullText, enabled]);

  return { revealed, done: doneRef.current };
}