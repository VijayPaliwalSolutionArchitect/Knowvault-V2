// ============================================================================
// App.jsx — Route table + shared UI chrome for KnowVault V3
// ============================================================================
import { Routes, Route, Navigate } from 'react-router-dom';

import ChatPage from './pages/ChatPage';
import AdminLayout from './pages/admin/AdminLayout';
import AdminDashboard from './pages/admin/AdminDashboard';
import AdminTenants from './pages/admin/AdminTenants';
import AdminDocuments from './pages/admin/AdminDocuments';
import AdminConnectors from './pages/admin/AdminConnectors';
import AdminEvalsGate from './pages/admin/AdminEvalsGate';
import AdminWebhooks from './pages/admin/AdminWebhooks';
import AdminSettings from './pages/admin/AdminSettings';
import LoginPage from './pages/admin/LoginPage';
import ToastHost from './components/ui/ToastHost';
import { isAuthed } from './api';

function RequireAuth({ children }) {
  return isAuthed() ? children : <Navigate to="/admin/login" replace />;
}

export default function App() {
  return (
    <>
      <Routes>
        {/* Client Org Portal Face */}
        <Route path="/" element={<ChatPage />} />

        {/* Admin Cluster */}
        <Route path="/admin" element={
          <RequireAuth>
            <AdminLayout />
          </RequireAuth>
        }>
          <Route index element={<AdminDashboard />} />
          <Route path="tenants" element={<AdminTenants />} />
          <Route path="tenants/:id/documents" element={<AdminDocuments />} />
          <Route path="connectors" element={<AdminConnectors />} />
          <Route path="evals" element={<AdminEvalsGate />} />
          <Route path="webhooks" element={<AdminWebhooks />} />
          <Route path="settings" element={<AdminSettings />} />
        </Route>

        <Route path="/admin/login" element={<LoginPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>

      <ToastHost />
    </>
  );
}
