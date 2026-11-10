// ============================================================================
// KnowVault V2 — Vite configuration
// ============================================================================
// The dev server proxies every /api -> http://localhost:8090 so the browser
// never hits a CORS wall during development. In production the backend is
// expected to serve the static dist/ build itself (or sit behind a reverse
// proxy that forwards /api to :8090), so the proxy rules here are purely a
// DX convenience — they have zero effect on the built bundle.
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // Forward backend traffic to the FastAPI service that owns the contract.
    proxy: {
      '/api': {
        target: 'http://localhost:8090',
        changeOrigin: true,
      },
    },
  },
  build: {
    // Keep chunk output readable for a flagship demo; not size-obsessed.
    outDir: 'dist',
    sourcemap: false,
  },
});