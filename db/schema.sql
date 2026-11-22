-- ============================================================================
-- KnowVault V3 — PostgreSQL 16 + pgvector Multi-Tenant Schema DDL
-- ============================================================================
-- Supports:
--   1. Shared-schema multi-tenancy with tenant_id foreign keys
--   2. Dual Operational Profiles: 'legal' vs 'enterprise'
--   3. Vector embeddings storage (1536/1024/768 dim via pgvector)
--   4. Pre-seeded golden enterprise & legal documents
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- 1. Tenants Table
CREATE TABLE IF NOT EXISTS tenants (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    display_name TEXT NOT NULL,
    brand_color TEXT DEFAULT '#2563eb',
    logo_url TEXT,
    operational_profile TEXT DEFAULT 'enterprise', -- 'legal' | 'enterprise'
    monthly_budget_usd NUMERIC(10, 2) DEFAULT 100.00,
    hard_cap_usd NUMERIC(10, 2) DEFAULT 150.00,
    current_spend_usd NUMERIC(10, 4) DEFAULT 0.0000,
    enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Documents Table
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    source_type TEXT NOT NULL,                     -- 'file' | 'web' | 'onedrive' | 'google_drive' | 'confluence' | 's3_storage'
    operational_profile TEXT NOT NULL,             -- 'legal' | 'enterprise'
    status TEXT DEFAULT 'indexed',                 -- 'queued' | 'parsing' | 'chunking' | 'indexing' | 'indexed' | 'failed'
    team_acls JSONB DEFAULT '["general"]'::jsonb,
    chunk_count INT DEFAULT 0,
    file_size_bytes BIGINT DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    indexed_at TIMESTAMPTZ DEFAULT NOW()
);

-- 3. Document Chunks Table with Vector Embeddings
CREATE TABLE IF NOT EXISTS chunks (
    id TEXT PRIMARY KEY,
    doc_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    tenant_id TEXT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    section_reference TEXT,                        -- e.g. "Article 21", "Section 4.2"
    page_number INT DEFAULT 1,
    team_acls JSONB DEFAULT '["general"]'::jsonb,
    operational_profile TEXT NOT NULL,
    embedding vector(1024),                        -- bge-m3 dense vector
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for lightning-fast retrieval
CREATE INDEX IF NOT EXISTS idx_chunks_tenant_profile ON chunks(tenant_id, operational_profile);
CREATE INDEX IF NOT EXISTS idx_documents_tenant ON documents(tenant_id);

-- 4. Connector Configs Table
CREATE TABLE IF NOT EXISTS connector_configs (
    tenant_id TEXT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    connector_type TEXT NOT NULL,
    enabled BOOLEAN DEFAULT FALSE,
    config_json JSONB NOT NULL,
    last_sync_at TIMESTAMPTZ,
    PRIMARY KEY (tenant_id, connector_type)
);

-- 5. Query Audit Logs Table
CREATE TABLE IF NOT EXISTS query_audit_logs (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL,
    query TEXT NOT NULL,
    answer TEXT NOT NULL,
    operational_profile TEXT NOT NULL,
    citations_count INT DEFAULT 0,
    refused BOOLEAN DEFAULT FALSE,
    cost_usd NUMERIC(10, 6) DEFAULT 0.000000,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- SEEDED GOLDEN DATASETS
-- ============================================================================
INSERT INTO tenants (id, name, display_name, brand_color, operational_profile, monthly_budget_usd, hard_cap_usd)
VALUES
    ('supreme-legal', 'Supreme Legal Corp', 'Supreme Legal AI Advisor', '#1e3a8a', 'legal', 200.00, 250.00),
    ('acme-corp', 'Acme Enterprises', 'Acme Corporate Knowledge Vault', '#0284c7', 'enterprise', 150.00, 200.00),
    ('mehta-law', 'Mehta & Associates', 'Mehta Law Chambers Portal', '#0f766e', 'legal', 100.00, 150.00)
ON CONFLICT (id) DO NOTHING;
