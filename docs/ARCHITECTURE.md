# KnowVault V2 — System Architecture

> **Author:** Vijay Paliwal — SHIVAM ITCS
> KnowVault V2 is a white-label, multi-tenant, 24/7 **AI document + legal advisor**
> with CHAT and VOICE modes, running on a fully-local LLM stack by default.

This document describes how the system is put together: the layered runtime,
the data flows for a chat turn and an ingestion job, the V2 **legal-guardrail**
mechanism, the multi-tenancy model, the voice pipeline, and the scalability
escape hatches.

---

## 1. High-Level Philosophy

Four principles drive every architectural decision:

1. **Multi-tenant by construction.** One shared PostgreSQL schema, but every
   row carries a `tenant_id` and every query is tenant-scoped at the SQL layer.
   Isolation is structural, not by convention.
2. **Provider-agnostic intelligence.** The LLM layer speaks one interface; the
   backend is `local` (Ollama) by default so confidential material stays on-box,
   but can be pointed at OpenAI / Anthropic / Google / Groq / LiteLLM with a
   single `.env` change.
3. **Ground everything, cite everything (V2).** Legal answers must carry hard
   citations sourced from *retrieved* chunks — never invented authority.
4. **Everything is `.env`-configurable.** No code changes to wire a new tenant,
   provider, vertical, or brand.

---

## 2. Layer Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                                │
│                                                                     │
│   Frontend (React + Vite)                     External systems      │
│   ┌───────────────┐   ┌───────────────┐       ┌────────────────┐    │
│   │ CHAT view     │   │ VOICE view    │       │ Webhook senders│    │
│   │ (text turn)   │   │ (STT→TTS loop)│       │ (SIEM/CRM/law  │    │
│   └───────┬───────┘   └───────┬───────┘       │  intake)       │    │
│           │                   │               └────────┬───────┘    │
│           └─────────┬─────────┘                       │             │
│                     ▼                                 ▼             │
│              Web Speech API                     POST /webhooks     │
│              (browser STT/TTS)                                      │
└─────────────────────┼──────────────────────────────────────────────┘
                      │ HTTP/JSON (W3C fetch, JWT bearer)
┌─────────────────────▼──────────────────────────────────────────────┐
│                        API LAYER (FastAPI, :8090)                  │
│                                                                     │
│  /api/v1/auth/*            /api/v1/tenants/{slug}/chat             │
│  /api/v1/admin/*           /api/v1/webhooks/{tenant}               │
│                                                                     │
│   JWT middleware  ·  tenant resolution  ·  role checks              │
└─────────────────────┬──────────────────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      SERVICE LAYER (business logic)                 │
│  services/llm.py        provider-agnostic LLM client              │
│  agents/legal.py        V2 legal-deduction + citation cross-check  │
│  core/security.py       JWT + PBKDF2 hashing                      │
│  core/db.py             async psycopg3 pool, tenant-scoped SQL     │
└─────────────────────┬──────────────────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────────────────┐
│                          RAG LAYER (rerank)                        │
│  retrieve()            embedding cosine search (numpy index)       │
│  chunk_text()          CHUNK_SIZE / CHUNK_OVERLAP                  │
│  lexical re-rank       TF hit boost for legal precision            │
└─────────────────────┬──────────────────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     INGESTION LAYER (multi-channel)                │
│  upload  ·  url-crawl  ·  webhook  ·  (inbox, wiring-ready)        │
│  parser.py  →  pipeline.py: parse → chunk → embed → index          │
└─────────────┬───────────────────────────────┬──────────────────────┘
              ▼                               ▼
┌─────────────────────────┐        ┌──────────────────────────────┐
│       PostgreSQL         │        │     SIDE INFRA               │
│  tenants · users · docs  │        │  Ollama (LLM + embeddings)   │
│  chunks · conversations  │        │  numpy vector index on disk  │
│  webhook_events · usage  │        │  data/uploads, data/index    │
│  (pg_trgm)               │        │                              │
└─────────────────────────┘        └──────────────────────────────┘
```

---

## 3. System Layers (walkthrough)

### 3.1 Client Layer
React + Vite SPA. Two primary surfaces:
- **CHAT view** — session history, streaming-friendly text turns, citation cards.
- **VOICE view** — mic capture → browser STT → text turn → TTS of the answer.
  In v0.1 speech runs through the **Web Speech API** (zero server infra,
  works in any modern browser); the engine is pluggable via
  `VOICE_ENGINE` (web | edge | azure | elevenlabs).

### 3.2 API Layer
FastAPI application on port `8090`. Stateless, JSON-over-HTTP, JWT bearer auth.
Endpoints are grouped under `/api/v1`:
- `auth/*` — login + first-superadmin bootstrap.
- `tenants/{slug}/chat` — the conversational turn (chat & voice use this).
- `admin/*` — platform/tenant administration.
- `webhooks/{tenant}` — server-to-server ingestion intakes.

### 3.3 Service Layer
Thin business-logic modules with no network/HTTP of their own:
- **LLM service** — one `get_llm()` interface; provider chosen by `LLM_PROVIDER`.
- **Legal agent** — the V2 differentiator (see §6).
- **Security** — JWT create/verify, PBKDF2-HMAC-SHA256 hashing (210k iterations).
- **DB** — lazy async psycopg3 pool, `fetch / fetchrow / execute`, and **all**
  statements tenant-scoped.

### 3.4 RAG Layer
The "R" retrieval. Two-stage for dense legal text:
1. **Embedding cosine search** over chunk vectors. Vectors live in a local
   `.npy` index (keyed by chunk id) so v0.1 needs **no vector database** — the
   whole stack runs local.
2. **Lexical re-rank** — cheap TF-overlap boost picks the best `RERANK_TOP_K`
   hits from the embedding candidates, sharpening precision on legal phrasing.

### 3.5 Ingestion Layer
Everything that puts documents into a tenant's corpus. Idempotent: re-ingesting
the same `(tenant, source_ref)` is a no-op (`status: skipped`), so webhooks and
retries never corrupt the index.

### 3.6 Storage Layer
- **PostgreSQL** — relational truth: tenants, users, documents, chunks,
  conversations, messages (with `citations` JSONB), webhook events, usage log.
- **Ollama** — local LLM + embeddings.
- **Filesystem** — `data/uploads` (raw), `data/index` (`.npy` vectors).

---

## 4. Data Flow — A Chat Turn

```
 Browser user types/voices a question
        │
        ▼
 POST /api/v1/tenants/{slug}/chat
        │  body: { question: "...", mode: "chat"|"voice", session_key }
        │  auth: JWT (optional — anonymous session_key allowed)
        ▼
 API Layer: resolve tenant by slug, verify it is_active
        │
        ▼
 Service: load conversation history (last N messages)
        │
        ▼
 RAG: retrieve(question, tenant_id)
        │  1. embedding cosine search on tenant's chunks
        │  2. lexical re-rank → top RERANK_TOP_K Candidate chunks
        │  3. build Citation objects (legal_citation, title, url, snippet)
        │
        ▼
 Agent: legal_answer(...)  ──┐
        │                     │
        ▼                     │ drives
 Response: answer + points  ◄─┘ LLM (JSON mode) with retrieved chunks
                 + citations + disclaimer in system prompt
        │
        ▼
 Persist: insert conversation + message (with citations JSONB),
          insert usage_log(tenant_id, tokens)
        │
        ▼
 Return JSON → React renders answer + citation cards
        │
        ▼ (voice mode)
 Browser TTS speaks the answer
```

**Key property:** the answer text and the citation list are both derived from
the *same* retrieved chunks; the model is explicitly forbidden to cite anything
outside that context (§6).

---

## 5. Data Flow — Ingestion (all channels converge)

```
 Channel A                         Channel B                      Channel C
 File upload (admin)               URL crawl (admin)              Webhook POST
        │                                │                              │
        ▼                                ▼                              ▼
 parser.py parse_bytes           parser.fetch_url_to_text       webhook_events row
        │                                │                     (idempotency key,
        ▼                                ▼                      payload validated)
 dict of parsed sources ──────────────►  ▼
                                      ParsedSource (text, title, mime, source_type)
                                                │
                                                ▼
 pipeline.ingest_source(tenant_id, source)
    1. idempotency: skip if (tenant, source_ref) exists
    2. guess_doc_type → generic | constitution | case_law | statute
    3. INSERT documents (status=ingesting)
    4. chunk_text → N chunks (CHUNK_SIZE/CHUNK_OVERLAP)
    5. embed_texts → .npy vectors, CHUNK_ID → embedding_ref
    6. INSERT chunks rows (legal_citation / legal_type / source_url metadata)
        │
        ▼
 documents.status = ingested | partial | failed
        │
        ▼
 ready for retrieval by the chat turn
```

---

## 6. The V2 Legal Guardrail Flow

The **legal advisor** is not a chatbot that *talks about* law — it's a
**grounded reasoning agent**. It refuses to fabricate authority by construction:

```
                  ┌─────────────────────────────────────────┐
                  │          USER QUESTION                  │
                  └───────────────────┬─────────────────────┘
                                      ▼
  1. RETRIEVE      ┌──────────────────────────────────────┐
     grounded      │ retrieve(question, tenant_id)        │
     chunks        │ → candidate chunks each carrying      │
     with legal    │   legal_citation + legal_type +       │
     metadata      │   source_title + source_url           │
                  └───────────────────┬─────────────────────┘
                                      ▼
  2. CROSS-CHECK   ┌──────────────────────────────────────────────────┐
     citations     │ Retained Citation set R = {supports answer}       │
     against       │ 1. chunks where the citation text actually        │
     retrieved     │    appears in the retrieved context               │
     only          │ 2. re-ranked, exact legal metadata kept           │
                  └───────────────────┬────────────────────────────────┘
                                      ▼
  3. ANSWER        ┌──────────────────────────────────────────────────┐
     (structured   │ LLM (JSON mode, low temp 0.2) is prompted with   │
     JSON, forced  │ the SYSTEM LEGAL-MODE prompt + R as context.     │
     citations)    │ It MUST emit: {answer, points[], citations[],    │
                   │              grounded: bool, gap: string}        │
                   │ It MUST cite into R ONLY.                        │
                  └───────────────────┬───────────────────────────────┘
                                      ▼
  4. CROSS-CHECK   ┌──────────────────────────────────────────────────┐
     (hard)        │ model-cited items are verified against R.        │
     _crosscheck_  │ Any citation with no corresponding retrieved     │
     citations     │ chunk → DROPPED (never shown to the user).       │
                  └───────────────────┬───────────────────────────────┘
                                      ▼
  5. RENDER        answer + verified citations (title, url,            │
                   legal_citation), disclaimer, ["gap in context"]    │
```

**Guarantee:** the citation cards rendered in the UI only ever point back at
chunks that were actually retrieved for this question. The model cannot name an
Article, Section, or case that isn't in the provided context — titles and URLs
for anything not verified are stripped before the answer leaves the API.

---

## 7. Multi-Tenancy Model

- **Shared schema, row-level isolation.** One database, one set of tables;
  `tenant_id` on every row. All queries are scoped by tenant at the SQL layer.
- **Tenant = white-label client** (`tenants` table): slug, name, brand color,
  logo, language, LLM provider/model override, `legal_mode`, `citation_forced`,
  `voice_enabled`, custom persona prompt, `site_sources` allowlist, webhook secret.
- **Three role tiers** (`users.role`):
  - `superadmin` — platform-wide, `tenant_id = NULL`. Creates tenants, configures
    everything, administers the platform.
  - `admin` — scoped to one tenant. Manages that tenant's docs, users, branding.
  - `member` — scoped to one tenant. Uses chat/voice only.
- **Corpus isolation** — chunks, documents, conversations, messages, usage are all
  tenant-scoped. Tenant A can never surface Tenant B's content.
- Seed tenants demo the model: `supreme-legal` (Constitution + case law, legal mode
  ON) and `mehta-law` (firm workspace, teal branding).

---

## 8. Voice Pipeline

```
 ┌──────────┐   VAD/mic   ┌──────────────┐   speech  ┌───────────────────┐
 │  Browser │ ──────────► │  Web Speech  │ ────────► │  text question    │
 │   mic    │             │  STT (en-IN) │           │                   │
 └──────────┘             └──────────────┘           └─────────┬─────────┘
                                                               ▼
                                              same /api/v1/tenants/{slug}/chat
                                                (VOICE mode flag, session_key)
                                                               │
                                                               ▼
 ┌──────────┐   audio  ┌──────────────┐   answer  ┌───────────────────┐   │
 │ speakers │ ◄────── │  Web Speech   │ ◄─────── │  tooled answer +   │ ◄─┘
 └──────────┘         │  TTS (en-IN)  │          │  citations rendered│
                      └──────────────┘          └────────────────────┘
           (engine swappable: VOICE_ENGINE = edge|azure|elevenlabs)
```

- **v0.1** uses the browser's **Web Speech API** — zero server dependency. STT and
  TTS both run in the browser; voice latency is mostly network to the API.
- Voice turns are recorded as normal `messages` with `mode='voice'`, so history and
  citations work identically to text.
- Swapping engines (Edge/Azure/ElevenLabs) only changes the speech layer; the
  conversational pipeline is untouched.

---

## 9. Ingestion Channels (summary)

| Channel | How it arrives | Idempotency key |
|---------|----------------|-----------------|
| **Upload** | Admin uploads PDF/DOCX/TXT/HTML → `parser.parse_bytes` | `(tenant, source_ref=filename)` |
| **URL crawl** | Admin submits URL → `fetch_url_to_text`, politeness/timeout controls | `(tenant, source_ref=url)` |
| **Webhook** | `POST /api/v1/webhooks/{tenant}` JSON `doc`/`url`/`batch`/`case` | `(tenant, event_id)` + webhook secret |
| **Inbox** | Watched e-mail (wiring-ready in v0.1) | `(tenant, source_ref)` |

All four converge on `pipeline.ingest_source`, so every channel inherits the same
chunking, embedding, metadata, and dedup guarantees.

---

## 10. Scalability & Evolution Path

KnowVault scales **up** (single box, more tenants) before scaling **out**:

- **Vector index** — v0.1 keeps `.npy` vectors on disk (portable, zero-VM). Above
  ~50k chunks swap to **pgvector** (or **Qdrant**) with the same `retrieve()`
  interface — see `docs/DEPLOYMENT.md` §7.
- **Connection pooling** — psycopg3 async pool (`DB_POOL_MIN`/`DB_POOL_MAX`).
- **Observability** — `usage_log` per tenant ready for billing; `TRACING_ENABLED`
  hooks to Langfuse/LiteLLM.
- **Provider swap** — moving a tenant to a cloud LLM is a per-tenant `.env`/admin
  override; no backend change.

---

## 11. Configuration Surface (`.env`)

| Group | Keys (abridged) |
|-------|-----------------|
| App | `APP_NAME`, `APP_ENV`, `API_PORT`, `WEB_ORIGIN`, `LOG_LEVEL` |
| DB | `DATABASE_URL`, `DB_POOL_MIN`, `DB_POOL_MAX` |
| LLM | `LLM_PROVIDER`, `LLM_MODEL`, `LLM_TEMPERATURE`, `OLLAMA_BASE_URL`, cloud keys |
| Retrieval | `EMBED_DIM`, `CHUNK_SIZE`, `CHUNK_OVERLAP`, `TOP_K`, `RERANK_TOP_K` |
| Ingestion | `UPLOAD_DIR`, `INDEX_DIR`, `CRAWL_*`, `LEGAL_SITE_SOURCES` |
| Legal | `LEGAL_MODE_ENABLED`, `LEGAL_KB_NAME`, `LEGAL_CITATION_FORCED`, `LEGAL_DISCLAIMER` |
| Voice | `VOICE_ENABLED`, `VOICE_ENGINE`, `VOICE_INPUT_LANG`, `VOICE_RESPONSE_LANG` |
| Auth | `SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `ADMIN_FIRST_*` |
| Observability | `TRACING_ENABLED`, `LANGFUSE_*` |
| Ops | `DEPLOY_SUBDOMAIN`, `BACKUP_CRON` |

See the fully-annotated `.env.example` in the repo root.

---

*© Vijay Paliwal — SHIVAM ITCS. KnowVault V2. Proprietary flagship demo.*