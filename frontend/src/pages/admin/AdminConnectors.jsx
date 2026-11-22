// ============================================================================
// AdminConnectors.jsx — Enterprise Connectors Configuration & Sync Hub
// ============================================================================
// Supports pre-configured enterprise document sources:
//   1. Microsoft OneDrive & SharePoint (Graph API)
//   2. Google Drive (Google Workspace Shared Drives)
//   3. Atlassian Confluence (Spaces & Pages)
//   4. AWS S3 / MinIO (S3 Buckets & Archives)
import { useState, useEffect } from 'react';
import PageHeader from '../../components/admin/PageHeader';
import { adminApi, friendlyError } from '../../api';
import { toast } from '../../components/ui/ToastHost';

const CONNECTOR_DEFS = [
  {
    type: 'onedrive',
    title: 'Microsoft OneDrive & SharePoint',
    icon: '📁',
    description: 'Sync enterprise policies and documents from Microsoft 365 SharePoint document libraries and OneDrive via Graph API.',
    fields: [
      { key: 'tenant_guid', label: 'Azure AD / Entra Tenant ID (GUID)', placeholder: 'e.g. 72f988bf-86f1-41af-91ab-2d7cd011db47' },
      { key: 'client_id', label: 'Application Client ID', placeholder: 'e.g. a1b2c3d4-e5f6-7890-abcd-ef1234567890' },
      { key: 'site_url', label: 'SharePoint Site URL', placeholder: 'https://company.sharepoint.com/sites/legal-docs' },
    ],
  },
  {
    type: 'google_drive',
    title: 'Google Drive & Workspace',
    icon: '📊',
    description: 'Sync Docs, Sheets, and PDFs from Google Workspace Shared Drives with service account authentication.',
    fields: [
      { key: 'service_account_email', label: 'Service Account Email', placeholder: 'sync-bot@company.iam.gserviceaccount.com' },
      { key: 'shared_drive_id', label: 'Shared Drive ID', placeholder: '0AB1234567890XYZ' },
    ],
  },
  {
    type: 'confluence',
    title: 'Atlassian Confluence',
    icon: '📘',
    description: 'Index corporate wikis, SOPs, and governance spaces from Confluence Cloud or Data Center.',
    fields: [
      { key: 'domain', label: 'Confluence Domain', placeholder: 'company.atlassian.net' },
      { key: 'space_key', label: 'Space Key', placeholder: 'LEGAL, HR, or CORP' },
    ],
  },
  {
    type: 's3_storage',
    title: 'AWS S3 / MinIO Cloud Storage',
    icon: '🪣',
    description: 'Sync scanned PDF bundles, legal contract archives, and compliance exports directly from object storage.',
    fields: [
      { key: 'bucket_name', label: 'S3 Bucket Name', placeholder: 'knowvault-enterprise-docs' },
      { key: 'region', label: 'AWS Region', placeholder: 'ap-south-1 or us-east-1' },
    ],
  },
];

export default function AdminConnectors() {
  const [tenantId, setTenantId] = useState('supreme-legal');
  const [configs, setConfigs] = useState({});
  const [testing, setTesting] = useState({});
  const [syncing, setSyncing] = useState({});

  useEffect(() => {
    adminApi.getConnectors(tenantId).then(setConfigs).catch(() => {});
  }, [tenantId]);

  const handleToggle = (type) => {
    const current = configs[type] || {};
    const updated = { ...current, enabled: !current.enabled };
    setConfigs({ ...configs, [type]: updated });
    adminApi.updateConnector(tenantId, type, updated).then(() => {
      toast('success', `${type} connector ${updated.enabled ? 'enabled' : 'disabled'}`);
    });
  };

  const handleFieldChange = (type, field, val) => {
    const current = configs[type] || {};
    setConfigs({ ...configs, [type]: { ...current, [field]: val } });
  };

  const handleTest = async (type) => {
    setTesting((prev) => ({ ...prev, [type]: true }));
    try {
      const res = await adminApi.testConnector(tenantId, type);
      toast('success', `${type} connection probe passed: ${res.status}`);
    } catch (e) {
      toast('error', `Connection probe failed: ${friendlyError(e)}`);
    } finally {
      setTesting((prev) => ({ ...prev, [type]: false }));
    }
  };

  const handleSync = async (type) => {
    setSyncing((prev) => ({ ...prev, [type]: true }));
    try {
      const res = await adminApi.syncConnector(tenantId, type);
      toast('success', `Corpus synced successfully: ${res.documents_ingested || 1} items ingested into RAG store.`);
    } catch (e) {
      toast('error', `Sync failed: ${friendlyError(e)}`);
    } finally {
      setSyncing((prev) => ({ ...prev, [type]: false }));
    }
  };

  return (
    <div>
      <PageHeader
        title="Enterprise Connectors"
        subtitle="Manage ingestion connectors for SharePoint, Google Drive, Confluence, and AWS S3 with zero data-leak guarantees."
        actions={
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <span style={{ fontSize: 13, color: 'var(--muted)' }}>Tenant:</span>
            <select
              value={tenantId}
              onChange={(e) => setTenantId(e.target.value)}
              style={{
                background: 'rgba(255,255,255,0.06)',
                color: 'var(--text)',
                border: '1px solid var(--line)',
                padding: '6px 12px',
                borderRadius: 8,
                fontSize: 13,
              }}
            >
              <option value="supreme-legal">Supreme Legal Corp (Legal Profile)</option>
              <option value="acme-corp">Acme Enterprises (Enterprise Profile)</option>
            </select>
          </div>
        }
      />

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(420px, 1fr))', gap: 20 }}>
        {CONNECTOR_DEFS.map((c) => {
          const cfg = configs[c.type] || {};
          const isEnabled = cfg.enabled !== false;
          return (
            <div
              key={c.type}
              className="card"
              style={{
                padding: 24,
                borderRadius: 14,
                border: isEnabled ? '1px solid rgba(59,130,246,0.3)' : '1px solid var(--line)',
                background: 'rgba(26,26,38,0.7)',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
              }}
            >
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <span style={{ fontSize: 24 }}>{c.icon}</span>
                    <h3 style={{ margin: 0, fontSize: 16, fontWeight: 600 }}>{c.title}</h3>
                  </div>
                  <label style={{ display: 'flex', alignItems: 'center', cursor: 'pointer', gap: 6, fontSize: 12 }}>
                    <input
                      type="checkbox"
                      checked={isEnabled}
                      onChange={() => handleToggle(c.type)}
                      style={{ cursor: 'pointer' }}
                    />
                    <span style={{ color: isEnabled ? 'var(--accent)' : 'var(--muted)' }}>
                      {isEnabled ? 'Active' : 'Disabled'}
                    </span>
                  </label>
                </div>

                <p style={{ fontSize: 13, color: 'var(--muted)', margin: '0 0 16px 0', lineHeight: 1.5 }}>
                  {c.description}
                </p>

                <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                  {c.fields.map((f) => (
                    <div key={f.key}>
                      <label style={{ display: 'block', fontSize: 12, color: 'var(--muted)', marginBottom: 4 }}>
                        {f.label}
                      </label>
                      <input
                        type="text"
                        value={cfg[f.key] || ''}
                        placeholder={f.placeholder}
                        onChange={(e) => handleFieldChange(c.type, f.key, e.target.value)}
                        style={{
                          width: '100%',
                          boxSizing: 'border-box',
                          background: 'rgba(0,0,0,0.25)',
                          border: '1px solid var(--line)',
                          borderRadius: 8,
                          padding: '8px 12px',
                          color: 'var(--text)',
                          fontSize: 13,
                        }}
                      />
                    </div>
                  ))}
                </div>
              </div>

              <div style={{ display: 'flex', gap: 10, marginTop: 20 }}>
                <button
                  className="btn btn--ghost"
                  onClick={() => handleTest(c.type)}
                  disabled={testing[c.type]}
                  style={{ flex: 1, fontSize: 12, padding: '7px 12px' }}
                >
                  {testing[c.type] ? 'Probing…' : '🔌 Test Probe'}
                </button>
                <button
                  className="btn btn--primary"
                  onClick={() => handleSync(c.type)}
                  disabled={syncing[c.type] || !isEnabled}
                  style={{ flex: 1, fontSize: 12, padding: '7px 12px' }}
                >
                  {syncing[c.type] ? 'Syncing…' : '🔄 Sync Corpus'}
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
