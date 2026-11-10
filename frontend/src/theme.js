// ============================================================================
// theme.js — Single source of truth for the KnowVault design system.
// ============================================================================
// Centralising every colour, spacing scale, radius, shadow, font and motion
// token here means the whole app can be re-skinned (new tenant brand, dark
// variant, density overhaul) by editing exactly one file. The CSS in
// src/styles applies some of these, while component inline styles on the
// admin side consume them directly — both are driven by this object so they
// can never drift apart.
const theme = {
  // ---- Brand palette -------------------------------------------------------
  // purple is THE KnowVault mark. Later, when a tenant config arrives it can
  // override `brand` with its own hue while keeping the same tonal ladder.
  brand: {
    DEFAULT: '#7c3aed',   // violet-600 — primary action / focus
    strong: '#6d28d9',    // violet-700 — hover, pressed states
    soft: '#a78bfa',      // violet-400 — accents, glows
    pale: '#ede9fe',      // violet-100 — chips, soft fills
    faint: '#f5f3ff',     // violet-50  — backgrounds, subtle
  },

  // ---- Neutrals (charcoal glass base) ------------------------------------
  ink: {
    bg: '#0b0b14',        // page background (deep near-black plum)
    panel: '#14141f',     // glass panels / cards
    panel2: '#1c1c2a',    // raised surfaces
    line: 'rgba(255,255,255,0.08)', // hairline borders
    lineStrong: 'rgba(255,255,255,0.14)',
    text: '#f4f4f8',      // primary text
    muted: '#9a9ab0',     // secondary text
    faint: '#6b6b80',     // tertiary / disabled
    overlay: 'rgba(7,7,14,0.62)', // modal scrims
  },

  // ---- Semantic (status) ---------------------------------------------------
  status: {
    success: '#34d399',
    warning: '#fbbf24',
    danger: '#fb7185',
    info: '#60a5fa',
    onDark: '#0b0b14',    // text colour that sits on a bright status pill
  },

  // ---- Spacing scale (px) — always 4px grid, never hard-code raw values. --
  space: {
    xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32, xxxl: 48,
  },

  // ---- Radii --------------------------------------------------------------
  radius: {
    sm: 8, md: 12, lg: 16, xl: 22, pill: 999,
  },

  // ---- Elevation / shadows ------------------------------------------------
  // Soft, low-opacity shadows tuned for dark glass so edges read as depth
  // rather than harsh black boxes.
  shadow: {
    panel: '0 10px 40px -12px rgba(0,0,0,0.55)',
    glow: '0 0 0 1px rgba(124,58,237,0.35), 0 12px 48px -8px rgba(124,58,237,0.45)',
    card: '0 6px 24px -8px rgba(0,0,0,0.5)',
  },

  // ---- Typography ------------------------------------------------
  font: {
    // Space Grotesk carries the hero/product voice; Inter the dense tooling.
    display: `'Space Grotesk', 'Inter', system-ui, sans-serif`,
    body: `'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif`,
    mono: `'SF Mono', 'Cascadia Code', 'Fira Code', Menlo, monospace`,
  },

  // ---- Motion tokens (kept in one place so timing stays coherent) ---------
  motion: {
    fast: '160ms',
    base: '260ms',
    slow: '480ms',
    ease: 'cubic-bezier(0.22, 1, 0.36, 1)', // premium "out-expo" style curve
  },

  // ---- Default white-label brand (self-hosted demo tenant). ---------------
  // The chat page overrides these live from GET /tenants/public/:slug when a
  // slug is provided via ?slug= ; falling back to this keeps the app instantly
  // usable with no backend running.
  defaultTenant: {
    name: 'KnowVault',
    tagline: 'AI Legal Advisor',
    brand_color: '#7c3aed',
    primary_lang: 'en',
    legal_mode: false,
    citation_forced: true,
    voice_enabled: true,
  },
};

export default theme;