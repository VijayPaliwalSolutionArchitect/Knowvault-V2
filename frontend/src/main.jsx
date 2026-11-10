// ============================================================================
// main.jsx — Application bootstrap.
// ============================================================================
// Mounts <App/> (router provider + global providers) into the #root element.
// Keep this file as thin as possible; providers/layout live in App.jsx.
import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';

import App from './App';

// Global stylesheet — design tokens are pulled from theme.js via CSS custom
// properties (see :root in index.css) so JS and CSS always agree.
import './styles/index.css';

// React 18's createRoot API — concurrent rendering under the hood, no
// StrictMode double-invocation surprises for our demo (kept intentionally
// light to avoid duplicate effect payloads in dev).
ReactDOM.createRoot(document.getElementById('root')).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>
);