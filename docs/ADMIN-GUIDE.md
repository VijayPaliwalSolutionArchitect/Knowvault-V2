# KnowVault V2 — Admin Guide

> **Author:** Vijay Paliwal — SHIVAM ITCS
> A narrative walkthrough of the KnowVault V2 admin panel — the control room for
> tenants, users, documents, ingestion, the LLM layer, legal mode, and branding.

This guide assumes the stack is running per [`docs/RUNNING.md`](./RUNNING.md) and
you're logged in as the **superadmin**. Everything described here is also
reachable via the REST API in [`docs/API.md`](./API.md).

---

## 1. Log In as Admin

1. Open **http://localhost:5173**.
2. If this is a fresh install and no superadmin exists, use the **bootstrap**
   flow with the `ADMIN_FIRST_EMAIL` / `ADMIN_FIRST_PASSWORD` values from `.env`
   (or call `POST /api/v1/auth/bootstrap`).
3. Otherwise log in with your superadmin credentials.

After login you land on the **Platform overview**: a list of all tenants, with the
two seeded demos (`supreme-legal`, `mehta-law`), usage metering summaries, and a
"New tenant" action.

**Role reminder**

| Role | Scope | Can do |
|------|-------|--------|
| `superadmin` | platform-wide | create/manage tenants, all admin actions |
| `admin` | one tenant | that tenant's docs, users, branding, LLM, legal mode |
| `member` | one tenant | chat + voice only |

---

## 2. Create a Tenant

A tenant is your **white-label client** — a law firm, compliance desk, or
enterprise. Each gets an isolated corpus and independent branding.

1. Click **New tenant**.
2. Fill in:
   - **Slug** (URL-safe identifier, e.g. `kapoor-law`) — used in
     `/api/v1/tenants/{slug}/chat`.
   - **Name** (display name) and **Description**.
   - **Brand color** (e.g. `#0d9488`), **Logo URL** (optional).
   - **Primary language** (default `en-IN`).
   - **LLM provider / model** overrides (leave as "inherit local" for the
     default `qwen2.5`).
   - **Legal mode** toggle (V2 advisor on/off) and **Citation forced** toggle.
   - **Voice enabled** + voice engine.
   - **Custom persona prompt** — a firm-specific briefing the model follows.
   - **Site sources** allowlist (JSON array of URLs the crawler may target).
3. Save. The tenant is `is_active` and immediately usable in chat.

> 💡 The seeded `supreme-legal` tenant ships with `legal_mode=true`,
> `citation_forced=true`, and a legislation/case-law `site_sources` allowlist —
> it's the **V2 demo** out of the box.

### Tenancy isolation
Each tenant's documents, chunks, conversations, messages, and usage rows carry
that tenant's `tenant_id`. Tenant B can never read Tenant A's corpus — isolation
is enforced at the SQL layer, not by convention.

---

## 3. Upload Documents

1. Open a tenant → **Documents** tab.
2. Click **Upload** and select files. Supported (via the parser): **PDF, DOCX,
   TXT, HTML** (`.md`/`.json` accepted on a best-effort basis).
3. The **ingestion pipeline** runs:
   - parse bytes → extract text → auto-detect **doc type**
     (`generic` / `constitution` / `case_law` / `statute`)
   - chunk at `CHUNK_SIZE` (900 chars, 150 overlap)
   - embed each chunk via Ollama → store vector on disk
   - insert `chunks` rows with **legal metadata** (`legal_citation`,
     `legal_type`, `source_url`) so the legal advisor can cite them.
4. Status transitions: `pending → ingesting → ingested | partial | failed`.
   Idempotent re-uploads of the *same filename* are reported as `skipped`.

**Best practice for legal corpora:** upload the Constitution as a
`constitution`-typed source, statutes as `statute`, and case judgments as
`case_law`. The doc-type metadata sharpens the V2 advisor's citations.

---

## 4. Ingest by URL (crawl)

For public legal sources (legislation portals, case databases):

1. Tenant → **Ingest** → **URL**.
2. Enter the URL. The crawler is polite and bounded by `.env`:
   - `CRAWL_MAX_DEPTH=1`, `CRAWL_MAX_PAGES_PER_SITE=50`
   - `CRAWL_POLITENESS_S=1.0` (rate, be nice to legal sites)
   - `CRAWL_TIMEOUT_S=30`, custom user-agent `KnowVaultBot/2.0`
   - Only fetches hosts in the tenant's `site_sources` allowlist (respecting the
     global `LEGAL_SITE_SOURCES` default).
3. The fetched text runs the same parse → chunk → embed → index pipeline and is
   stored under `source_type = 'url'` with the source URL as the citation link.

> Cross-site crawling of *arbitrary* URLs is rate-limited and allow-list-gated.
> For a live demo of legislation lookup, target `legislative.gov.in` /
> `cdnbbsr.s3waas.gov.in` / `www.mca.gov.in`, which are pre-allowlisted.

---

## 5. Set Up a Webhook

Server-to-server ingestion with **idempotency + a shared secret**:

### 5.1 Get your tenant's webhook endpoint
Every tenant receives data at:

```
POST http://localhost:8090/api/v1/webhooks/{tenant_slug}
```

### 5.2 Set the secret
In the tenant's **Webhooks** settings, generate/confirm the `webhook_secret`.
Your sender must send it to satisfy auth (e.g. header `X-Webhook-Secret`).

### 5.3 Post a payload
Supported `payload_type`s: `doc` (raw text), `url` (crawl a URL), `batch`
(multiple items), `case` (a case-law source).

```bash
curl -s -X POST http://localhost:8090/api/v1/webhooks/supreme-legal \
  -H "Content-Type: application/json" \
  -H "X-Webhook-Secret: <tenant-secret>" \
  -d '{
        "event_id": "evt-0001",
        "payload_type": "url",
        "payload": { "url": "https://legislative.gov.in/..." }
      }'
```

### 5.4 Track the event
Each intake writes a `webhook_events` row keyed by `(tenant_id, event_id)` —
duplicate `event_id`s are **dropped** (idempotent). Status: `received →
processed | failed`. The webhook log doubles as an **audit + metering** trail for
billing or compliance proof.

> Use the webhook channel to connect external systems (CRMs, document stores,
> SIEMs) so documents ingest automatically with zero human steps.

---

## 6. Configure LLM / Provider

Every tenant can override the platform default LLM — a **white-label** feature so
different clients can run different models or budgets.

1. Tenant → **Settings → Intelligence**.
2. Choose the **provider**: `local` (Ollama — default, private) or a cloud provider
   (`openai` / `anthropic` / `google` / `groq` / `litellm`).
3. Pick the **model** (default `qwen2.5:latest`).
4. Tune **temperature** (legal mode recommends a low `0.2` for determinism) and
   **max tokens**.

Platform defaults come from `.env`:

| Env | Default | Meaning |
|-----|---------|---------|
| `LLM_PROVIDER` | `local` | default provider |
| `LLM_MODEL` | `qwen2.5:latest` | default model |
| `LLM_TEMPERATURE` | `0.2` | low = deterministic answers |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | local LLM endpoint |

> ⚖️ **Privacy default:** keep `local` for confidential legal/corporate material —
> text never leaves the machine. Cloud providers require their API keys in `.env`.
> The model you must have pulled is the one named in `LLM_MODEL` (default
> `ollama pull qwen2.5`).

---

## 7. Legal Mode Toggle (V2)

The heart of the V2 product.

1. Tenant → **Settings → Legal Advisor (V2)**.
2. **Enable legal mode** — when ON, answers are primed to reason over the
   Constitution + case law in the tenant corpus and to **cite inline**.
3. **Force citations** — when ON, every factual answer must carry structural
   citations (`Article 21`, `Section 302 IPC`, case names) **cross-checked
   against what was actually retrieved**. Unverifiable citations are dropped
   before the answer reaches the user (no fabricated authority).
4. Optionally edit the **custom persona prompt** with firm-specific briefing.

A legal-mode answer renders with **citation cards** (title, clickable source URL,
legal citation, supporting snippet) plus the configurable **disclaimer**
(`LEGAL_DISCLAIMER`).

> Behavior when OFF: the same RAG stack answers document questions but without the
> force-cited legal framing — useful for generic internal knowledge bases.

---

## 8. White-Label Branding

Make each client's portal *theirs*:

1. Tenant → **Settings → Branding**.
2. Set **brand color** (drives the UI accent), **logo URL**, **display name**, and
   **primary language**.
3. Set a **custom persona prompt** so the assistant speaks for that firm.

The branding is scoped per tenant and applies wherever that tenant's portal is
rendered — a real differentiator when selling one platform to many firms.

---

## 9. Users & Roles

1. Tenant → **Users**.
2. **Invite users** with email + password, assign `admin` or `member`.
   - `admin` — manages that tenant's docs/ingest/branding/legal mode.
   - `member` — chat + voice only.
3. Disable (deactivate) users who should lose access.

Platform **superadmins** are created in `.env` (`ADMIN_FIRST_*`) or via bootstrap
and are managed at the platform level, not per-tenant.

---

## 10. Observability & Metering

- **Usage log** — every query, voice second, and doc ingest is recorded per tenant
  (`usage_log`), ready to power pricing/reporting.
- **Webhook audit** — intake trail with idempotency keys.
- **Tracing** — `TRACING_ENABLED` wiring hooks to Langfuse / LiteLLM gateways for
  OpenAI-style observability at scale (wiring-ready in v0.1).

---

## 11. Admin Checklist (demo-day)

- [ ] Tenants `supreme-legal` and `mehta-law` visible & active.
- [ ] Constitution + a case-law source uploaded/ingested into `supreme-legal`.
- [ ] A webhook event ingested with a duplicate `event_id` correctly skipped.
- [ ] Legal mode ON with citations; a legal question returns citation cards.
- [ ] A "find the citation that does NOT exist" attack returns `grounded:false`,
      no fabricated citation.
- [ ] Two tenants show **different** branding (color/logo/name).
- [ ] Voice mode works in the browser (mic + TTS enabled).

---

*© Vijay Paliwal — SHIVAM ITCS. KnowVault V2. Proprietary flagship demo.*