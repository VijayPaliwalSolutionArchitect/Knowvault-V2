-- ============================================================
-- KnowVault V2 — "Supreme Legal Advisor"
-- Multi-tenant schema: white-label RAG portal + legal advisor
-- Shared-schema tenancy: EVERY row carries tenant_id.
-- PostgreSQL 16/18
-- ============================================================

BEGIN;

-- ------------------------------------------------------------
-- extensions
-- ------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS "pg_trgm";   -- fuzzy/fast search
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ------------------------------------------------------------
-- TENANTS (the white-label "clients")
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tenants (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    slug           TEXT UNIQUE NOT NULL,              -- url name, e.g. 'mehta-law'
    name           TEXT NOT NULL,                     -- display name
    description    TEXT,
    -- white-label theming
    brand_color    TEXT DEFAULT '#7c3aed',
    logo_url       TEXT,
    primary_lang   TEXT DEFAULT 'en-IN',
    -- config knobs (admin tunable per tenant)
    llm_provider   TEXT DEFAULT 'local',              -- local|openai|...
    llm_model      TEXT DEFAULT 'qwen2.5:latest',
    legal_mode     BOOLEAN DEFAULT TRUE,              -- V2 legal advisor on/off
    citation_forced BOOLEAN DEFAULT TRUE,             -- hard citations required
    voice_enabled  BOOLEAN DEFAULT TRUE,
    voice_engine   TEXT DEFAULT 'web',
    custom_prompt  TEXT,                              -- tenant persona/system prompt
    -- site-URL allowlist for the webhook/crawler verticals
    site_sources   JSONB DEFAULT '[]'::jsonb,         -- ["https://legislative.gov.in",...]
    webhook_secret TEXT,                              -- secret for webhook intake
    is_active      BOOLEAN DEFAULT TRUE,
    created_at     TIMESTAMPTZ DEFAULT now(),
    updated_at     TIMESTAMPTZ DEFAULT now()
);

-- ------------------------------------------------------------
-- USERS (admin + tenant users)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id      UUID REFERENCES tenants(id) ON DELETE CASCADE,
    email          TEXT NOT NULL,
    password_hash  TEXT NOT NULL,                      -- argon2/bcrypt
    full_name      TEXT,
    role           TEXT NOT NULL DEFAULT 'member',     -- superadmin|admin|member
    is_active      BOOLEAN DEFAULT TRUE,
    created_at     TIMESTAMPTZ DEFAULT now(),
    UNIQUE (tenant_id, email)
);

-- ------------------------------------------------------------
-- KNOWLEDGE BASE: DOCUMENTS (the RAG corpus source)
-- a document = one uploaded/ingested source (file, URL, webhook payload)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS documents (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id      UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    title          TEXT NOT NULL,
    source_type    TEXT NOT NULL,                  -- upload|url|webhook|inbox|crawl
    source_ref     TEXT,                           -- original filename / URL / webhook id
    doc_type       TEXT DEFAULT 'generic',         -- generic|constitution|case_law|statute
    mime_type      TEXT,
    size_bytes     BIGINT,
    status         TEXT DEFAULT 'pending',         -- pending|ingested|failed|partial
    ingested_at    TIMESTAMPTZ,
    error_msg      TEXT,
    created_at     TIMESTAMPTZ DEFAULT now(),
    UNIQUE (tenant_id, source_ref)
);

-- ------------------------------------------------------------
-- CHUNKS (the indexed pieces fed to retrieval)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS chunks (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id      UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    document_id    UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index    INT NOT NULL,                   -- order within document
    content        TEXT NOT NULL,
    -- legal metadata (V2 differentiator)
    legal_citation TEXT,                           -- "Article 21", "Section 302 IPC"
    legal_type     TEXT,                           -- article|section|case|ordinance
    source_title   TEXT,                           -- for the citation bubble
    source_url     TEXT,                           -- clickable source link
    -- embedding is stored OUTSIDE the DB (vector store / numpy file in v0.1)
    embedding_ref  TEXT,                           -- path/pointer to vector
    created_at     TIMESTAMPTZ DEFAULT now(),
    UNIQUE (document_id, chunk_index)
);
CREATE INDEX IF NOT EXISTS idx_chunks_tenant ON chunks(tenant_id);

-- ------------------------------------------------------------
-- CONVERSATIONS (chat sessions, voice or text)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS conversations (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id      UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id        UUID REFERENCES users(id) ON DELETE SET NULL,
    session_key    TEXT,                            -- anonymous web key
    mode           TEXT DEFAULT 'chat',             -- chat | voice
    title          TEXT,
    created_at     TIMESTAMPTZ DEFAULT now(),
    updated_at     TIMESTAMPTZ DEFAULT now()
);

-- ------------------------------------------------------------
-- MESSAGES
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS messages (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    tenant_id      UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    role           TEXT NOT NULL,                   -- user | assistant
    content        TEXT NOT NULL,
    -- citations surfaced for this assistant message
    citations      JSONB DEFAULT '[]'::jsonb,       -- [{title, url, legal_citation, snippet}]
    audio_href     TEXT,                            -- optional TTS audio link
    latency_ms     INT,
    created_at     TIMESTAMPTZ DEFAULT now()
);

-- ------------------------------------------------------------
-- WEBHOOK EVENTS (intake audit trail — metering + replay)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS webhook_events (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id      UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    event_id       TEXT,                            -- idempotency key
    payload_type   TEXT,                            -- doc|url|batch|case
    status         TEXT DEFAULT 'received',         -- received|processed|failed
    payload        JSONB,
    processed_at   TIMESTAMPTZ,
    error_msg      TEXT,
    created_at     TIMESTAMPTZ DEFAULT now(),
    UNIQUE (tenant_id, event_id)
);

-- ------------------------------------------------------------
-- USAGE METERING (per-tenant pricing view)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS usage_log (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id      UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    conversation_id UUID REFERENCES conversations(id) ON DELETE SET NULL,
    kind           TEXT NOT NULL,                   -- query|voice_second|doc_ingest
    tokens_in      INT DEFAULT 0,
    tokens_out     INT DEFAULT 0,
    created_at     TIMESTAMPTZ DEFAULT now()
);

-- indexes for tenant-scoped lookups
CREATE INDEX IF NOT EXISTS idx_docs_tenant    ON documents(tenant_id);
CREATE INDEX IF NOT EXISTS idx_msg_conv       ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_conv_tenant    ON conversations(tenant_id);
CREATE INDEX IF NOT EXISTS idx_usage_tenant   ON usage_log(tenant_id);
CREATE INDEX IF NOT EXISTS idx_usage_tenant_time ON usage_log(tenant_id, created_at);

-- ------------------------------------------------------------
-- SEED: platform + demo legal tenants (Constitution mode ON)
-- ------------------------------------------------------------
INSERT INTO tenants (slug, name, description, legal_mode, citation_forced, site_sources)
VALUES
  ('supreme-legal', 'SHIVAM ITCS — Supreme Legal Advisor',
   'Constitution of India + select landmark case-law. V2 legal-intelligence demo tenant.',
   TRUE, TRUE,
   '["https://legislative.gov.in","https://cdnbbsr.s3waas.gov.in","https://www.mca.gov.in"]'::jsonb)
ON CONFLICT (slug) DO NOTHING;

INSERT INTO tenants (slug, name, description, brand_color, legal_mode, citation_forced)
VALUES
  ('mehta-law', 'Mehta & Associates — Private Counsel',
   'Client white-label legal firm workspace (demo). Constitution + internal briefs.',
   '#0d9488', TRUE, TRUE)
ON CONFLICT (slug) DO NOTHING;

COMMIT;