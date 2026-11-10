-- =========================================================================
-- KnowVault V2 — Supreme Legal Advisor  ·  db/schema.sql
-- Multi-tenant schema for the white-label AI document/legal portal.
-- Apply with:  psql -U <user> -d knowvault -f db/schema.sql
-- =========================================================================

BEGIN;

-- ---- tenants -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS tenants (
    id            UUID PRIMARY KEY,
    slug          TEXT UNIQUE NOT NULL,
    name          TEXT NOT NULL,
    description   TEXT DEFAULT '',
    brand_color   TEXT DEFAULT '#7c3aed',
    logo_url      TEXT DEFAULT '',
    primary_lang  TEXT DEFAULT 'en-IN',

    -- per-tenant LLM (override platform default)
    llm_provider  TEXT DEFAULT 'local',
    llm_model     TEXT DEFAULT 'qwen2.5:latest',

    -- V2 legal-advisor toggles
    legal_mode        BOOLEAN DEFAULT TRUE,
    citation_forced   BOOLEAN DEFAULT TRUE,
    custom_prompt     TEXT DEFAULT '',

    -- voice
    voice_enabled BOOLEAN DEFAULT TRUE,
    voice_engine  TEXT DEFAULT 'web',

    -- site allowlist for crawler (JSON array of URLs)
    site_sources  JSONB DEFAULT '[]'::jsonb,

    -- webhook auth
    webhook_secret TEXT DEFAULT '',

    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- ---- users ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id            UUID PRIMARY KEY,
    email         TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name     TEXT DEFAULT '',
    role          TEXT NOT NULL DEFAULT 'member',  -- superadmin | admin | member
    tenant_id     UUID REFERENCES tenants(id) ON DELETE CASCADE,  -- NULL for superadmin
    is_active     BOOLEAN DEFAULT TRUE,
    created_at    TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_users_tenant ON users(tenant_id);

-- ---- documents (sources) ---------------------------------------------------
CREATE TABLE IF NOT EXISTS documents (
    id          UUID PRIMARY KEY,
    tenant_id   UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    source_type TEXT NOT NULL,      -- upload | url | webhook | crawl | seed
    source_ref  TEXT NOT NULL,      -- filename / url / event id (idempotency)
    doc_type    TEXT DEFAULT 'generic',  -- generic|constitution|case_law|statute
    mime_type   TEXT DEFAULT '',
    size_bytes  BIGINT DEFAULT 0,
    status      TEXT DEFAULT 'pending',  -- pending|ingesting|ingested|failed
    source_url  TEXT DEFAULT '',
    error_msg   TEXT DEFAULT '',
    created_at  TIMESTAMPTZ DEFAULT now(),
    ingested_at TIMESTAMPTZ,
    UNIQUE (tenant_id, source_ref)
);
CREATE INDEX IF NOT EXISTS idx_documents_tenant ON documents(tenant_id);
CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(status);

-- ---- chunks (knowledge atoms, RAG) -----------------------------------------
CREATE TABLE IF NOT EXISTS chunks (
    id              UUID PRIMARY KEY,
    tenant_id       UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    document_id     UUID REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index     INT DEFAULT 0,
    content         TEXT NOT NULL,

    -- legal metadata (V2)
    legal_citation  TEXT DEFAULT '',
    legal_type      TEXT DEFAULT '',   -- article|section|case|ordinance|generic
    source_title    TEXT DEFAULT '',
    source_url      TEXT DEFAULT '',
    embedding_ref   TEXT,              -- pointer into the local .npy index

    created_at      TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_chunks_tenant ON chunks(tenant_id);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(document_id);

-- ---- conversations & messages ----------------------------------------------
CREATE TABLE IF NOT EXISTS conversations (
    id          UUID PRIMARY KEY,
    tenant_id   UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    session_key TEXT NOT NULL DEFAULT '',   -- anonymous browser session
    mode        TEXT DEFAULT 'chat',        -- chat | voice
    title       TEXT DEFAULT '',
    created_at  TIMESTAMPTZ DEFAULT now(),
    updated_at  TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_conversations_tenant ON conversations(tenant_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS messages (
    id              UUID PRIMARY KEY,
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    tenant_id       UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    role            TEXT NOT NULL,            -- user | assistant
    content         TEXT NOT NULL,
    citations       JSONB DEFAULT '[]'::jsonb, -- [{title,url,legal_citation,legal_type,snippet}]
    points          JSONB DEFAULT '[]'::jsonb,
    grounded        BOOLEAN DEFAULT TRUE,
    gap             TEXT DEFAULT '',
    latency_ms      INT DEFAULT 0,
    created_at      TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id);

-- ---- webhook intake log ------------------------------------------------------
CREATE TABLE IF NOT EXISTS webhook_events (
    id           UUID PRIMARY KEY,
    tenant_id    UUID REFERENCES tenants(id) ON DELETE CASCADE,
    event_id     TEXT NOT NULL,
    payload_type TEXT DEFAULT 'url',    -- url | doc
    status       TEXT DEFAULT 'received',  -- received|processed|failed
    payload      JSONB DEFAULT '{}'::jsonb,
    error_msg    TEXT DEFAULT '',
    created_at   TIMESTAMPTZ DEFAULT now(),
    processed_at TIMESTAMPTZ,
    UNIQUE (tenant_id, event_id)
);
CREATE INDEX IF NOT EXISTS idx_webhook_tenant ON webhook_events(tenant_id, created_at DESC);

-- ---- usage / pricing ledger ----------------------------------------------------
CREATE TABLE IF NOT EXISTS usage_log (
    id              UUID PRIMARY KEY,
    tenant_id       UUID REFERENCES tenants(id) ON DELETE CASCADE,
    conversation_id UUID,
    kind            TEXT DEFAULT 'query',   -- query | upload | crawl
    created_at      TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_usage_tenant_time ON usage_log(tenant_id, created_at);

-- seed flag for legal demo corpus
CREATE TABLE IF NOT EXISTS app_flags (
    key   TEXT PRIMARY KEY,
    value TEXT DEFAULT '',
    updated_at TIMESTAMPTZ DEFAULT now()
);

COMMIT;