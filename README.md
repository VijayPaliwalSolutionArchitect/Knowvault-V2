<div align="center">

# 📚 KnowVault V2 — "Supreme Legal Advisor"

**A 24/7, white-label, multi-tenant AI document & legal advisor.**

Built by **Vijay Paliwal — SHIVAM ITCS** · Fully-local, privacy-first, ever-on.

![KnowVault V2 hero](./docs/assets/screenshot.png)

> *Insert hero screenshot of the CHAT + VOICE admin workspace here
> (`docs/assets/screenshot.png` — see the screenshot section below).*

**CHAT + VOICE modes · Full Admin Panel · Constitution-of-India legal advisor · White-label theming · Webhooks · Multi-channel ingestion · Runs entirely on your hardware.**

---

</div>

KnowVault V2 is the flagship **SHIVAM ITCS** product: a white-label, multi-tenant
**AI document + legal advisor** that answers questions in **CHAT** and **VOICE**
around the clock. Every tenant (law firm, compliance desk, enterprise) gets its
own branded, isolated knowledge base — and every answer can cite its source.

The **V2 twist**: KnowVault doesn't just chat about your documents. It can ingest
the **Constitution of India, statutes, and landmark case law**, then act as an
intelligent **legal advisor** that answers with **hard citations**
(*Article / Section / case name + clickable source*) and refuses to fabricate
authority.

Everything is `.env`-configurable. The default stack is **100% local**
(FastAPI + PostgreSQL + Ollama `qwen2.5`), so confidential legal and corporate
material never leaves your machines.

---

## ✨ Features

| Area | What you get |
|------|--------------|
| **💬 CHAT mode** | RAG-grounded conversational Q&A over each tenant's knowledge base. |
| **🎙️ VOICE mode** | Full voice Q&A loop (browser Web Speech STT + TTS), with pluggable engines. |
| **⚖️ Legal advisor (V2)** | Constitution-of-India + case-law aware answers with forced, cross-checked citations. |
| **🏢 Multi-tenant** | Shared-schema tenancy; every row carries `tenant_id`; isolated corpora per tenant. |
| **🎨 White-label** | Per-tenant brand color, logo, display name, language, and custom persona prompt. |
| **🛠️ Full admin panel** | Tenants, users, documents, ingestion, LLM/provider, legal mode, branding. |
| **🔗 Multi-channel ingestion** | Upload files · URL crawl · webhook intake (idempotent). |
| **🔒 Fully-local privacy** | Ollama default → data never leaves your box. Provider-agnostic LLM layer. |
| **📊 Observability-ready** | Per-tenant usage metering, trace hooks (Langfuse/LiteLLM wiring-ready). |

---

## 🚀 Quick Start (5 minutes)

> Full steps in [`docs/INSTALLATION.md`](./docs/INSTALLATION.md).

**Prerequisites:** Python 3.11+, Node 18+, PostgreSQL 16+, Ollama.

```bash
# 1. Clone
git clone https://github.com/SHIVAM-ITCS/KnowVault.git
cd KnowVault

# 2. Python backend
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt

# 3. Database
createdb knowvault                    # or: psql -c "CREATE DATABASE knowvault;"
psql -d knowvault -f db/schema.sql    # tables + seed tenants

# 4. Config
cp .env.example .env                 # then edit DATABASE_URL, SECRET_KEY, etc.

# 5. LLM
ollama pull qwen2.5

# 6. Run the API
uvicorn backend.main:app --host 0.0.0.0 --port 8090 --reload
```

In a **second terminal**:

```bash
cd frontend
npm install
npm run dev          # → http://localhost:5173
```

Open **http://localhost:5173**, log in as the seeded superadmin, pick the
`supreme-legal` demo tenant, and ask a Constitution question. 🎉

---

## 🧱 Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React + Vite (JSX, modern tooling) |
| **API** | FastAPI (Python 3.11+) |
| **Database** | PostgreSQL 16+ (shared-schema multi-tenancy, `pg_trgm` search) |
| **LLM** | Ollama `qwen2.5:latest` (default, local) or OpenAI / Anthropic / Google / Groq / LiteLLM |
| **Embeddings / Retrieval** | qwen2.5 embeddings, cosine + lexical re-rank (numpy index, fully local in v0.1) |
| **Auth** | JWT (HS256) + PBKDF2-HMAC-SHA256 password hashing |
| **Voice** | Browser Web Speech API (STT + TTS); pluggable Edge / Azure / ElevenLabs |
| **Async I/O** | psycopg3 async pool over asyncio |

---

## 🗂️ Project Structure

```
KnowVault/
├── .env.example              # every tunable, documented
├── db/
│   └── schema.sql            # tables + seed tenants (supreme-legal, mehta-law)
├── backend/
│   ├── main.py               # FastAPI app + router mounting
│   ├── api/
│   │   └── auth.py           # /api/v1/auth/login, /api/v1/auth/bootstrap
│   ├── agents/
│   │   └── legal.py          # V2 legal-deduction agent + citation cross-check
│   ├── core/
│   │   ├── config.py         # frozen, .env-driven Settings
│   │   ├── db.py             # async psycopg3 pool + tenant-scoped helpers
│   │   └── security.py       # JWT + PBKDF2 hashing
│   ├── ingest/
│   │   ├── parser.py         # PDF / DOCX / TXT / HTML extraction + URL fetch
│   │   └── pipeline.py       # source → parse → chunk → embed → index
│   ├── rag/
│   │   └── engine.py         # retrieve, chunk_text, embed, Citation model
│   └── services/
│       └── llm.py            # provider-agnostic LLM layer (Ollama/cloud)
└── frontend/
    ├── package.json
    ├── vite.config.js        # dev proxy → :8090
    └── src/
        ├── App.jsx
        ├── views/            # Chat, Voice, Admin pages
        └── components/
```

---

## 📚 Documentation

| Doc | Purpose |
|-----|---------|
| [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md) | System layers, mermaid diagram, data flows, legal-guardrail flow, multi-tenancy, voice & ingestion pipelines. |
| [`docs/INSTALLATION.md`](./docs/INSTALLATION.md) | Step-by-step local install from scratch. |
| [`docs/RUNNING.md`](./docs/RUNNING.md) | Ports, starting services, testing the chat API with `curl`, voice in the browser. |
| [`docs/ADMIN-GUIDE.md`](./docs/ADMIN-GUIDE.md) | Narrative admin walkthrough: tenants, ingestion, webhooks, LLM config, legal mode, branding. |
| [`docs/LEGAL-ADVISOR.md`](./docs/LEGAL-ADVISOR.md) | The V2 feature deep-dive: citations, the no-fabrication guarantee, disclaimer & ethics. |
| [`docs/API.md`](./docs/API.md) | Every endpoint: methods, auth, request/response schemas, sample `curl`. |
| [`docs/DEPLOYMENT.md`](./docs/DEPLOYMENT.md) | Production: VPS/Coolify, systemd, reverse proxy + SSL, backups, scaling. |
| [`docs/FUTURE-EXPANSION.md`](./docs/FUTURE-EXPANSION.md) | Roadmap: next features, integrations, scaling, monetization angles. |

---

## 🖥️ Screenshot

Capture the running app and save it at **`docs/assets/screenshot.png`**:

- Backend running on `:8090`, frontend on `:5173` (see `RUNNING.md`).
- Open the `supreme-legal` demo tenant, ask a legal question in **CHAT** and
  in **VOICE**, then screenshot the admin panel (tenants, documents, branding).

---

## ⚖️ Legal Disclaimer

KnowVault V2 is an **AI-assisted legal reference tool** and does **not** provide
legal advice. It is **not a substitute for qualified counsel**. Answers may be
incomplete or inaccurate; always verify citations and consult a licensed
attorney before acting. See [`docs/LEGAL-ADVISOR.md`](./docs/LEGAL-ADVISOR.md).

---

## 📄 License

**Proprietary / Internal flagship demo — © Vijay Paliwal, SHIVAM ITCS.**
All rights reserved. Source and documentation are provided for authorized
demonstration and internal use only. Redistribution or commercial exploitation
requires written permission from the author.

---

*"KnowVault V2 — your documents, your law, your rules, fully local."*
— **Vijay Paliwal, SHIVAM ITCS**