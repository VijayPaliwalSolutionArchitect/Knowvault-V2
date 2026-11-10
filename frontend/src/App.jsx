// ============================================================================
// App.jsx — Route table + shared UI chrome.
// ============================================================================
// Two top-level faces live here:
//   1. the public white-label CHAT surface ('/'), and
//   2. the ADMIN panel ('/admin'), nested for a shared layout & protection.
// A global Toast host renders once at the root so any child can signal an
// offline/error message over the top of the app.
import { Routes, Route, Outlet, Navigate } from 'react-router-dom';

import ChatPage from './pages/ChatPage';
import AdminLayout from './pages/admin/AdminLayout';
import AdminDashboard from './pages/admin/AdminDashboard';
import AdminTenants from './pages/admin/AdminTenants';
import AdminDocuments from './pages/admin/AdminDocuments';
import AdminWebhooks from './pages/admin/AdminWebhooks';
import AdminSettings from './pages/admin/AdminSettings';
import LoginPage from './pages/admin/LoginPage';
import ToastHost from './components/ui/ToastHost';
import { isAuthed } from './api';

// ---------------------------------------------------------------------------
// Route guard
// ---------------------------------------------------------------------------
// The admin routes all sit behind <RequireAuth/>. If the bearer token is
// missing we silently redirect to the login screen, and any 401 from the API
// (handled in AdminLayout via an effect) forces the same bounce.
function RequireAuth({ children }) {
  return isAuthed() ? children : <Navigate to="/admin/login" replace />;
}

export default function App() {
  return (
    <>
      {/* Product surfaces */}
      <Routes>
        <Route path="/" element={<ChatPage />} />

        {/* Admin cluster */}
        <Route path="/admin" element={
          <RequireAuth>
            <AdminLayout />
          </RequireAuth>
        }>
          <Route index element={<AdminDashboard />} />
          <Route path="tenants" element={<AdminTenants />} />
          <Route path="tenants/:id/documents" element={<AdminDocuments />} />
          <Route path="webhooks" element={<AdminWebhooks />} />
          <Route path="settings" element={<AdminSettings />} />
        </Route>

        {/* Public login lives OUTSIDE the guard */}
        <Route path="/admin/login" element={<LoginPage />} />

        {/* Everything unknown falls back to the chat product */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>

      {/* Global toast stack (see ToastHost) — errors surface gracefully here. */}
      <ToastHost />
    </>
  );
}