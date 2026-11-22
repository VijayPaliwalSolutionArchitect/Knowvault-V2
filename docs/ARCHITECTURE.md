# KnowVault V3 — Complete Enterprise System Architecture

**Product:** KnowVault V3 — Secure Multi-Tenant Enterprise RAG & Legal Advisor Platform  
**Owner:** SHIVAM ITCS (Principal: Vijay Paliwal)  
**Standard:** 5-Band Dual-Runtime Enterprise Architecture (.NET 8 LTS + Python 3.11+ + React 18 / Vite)

---

## 1. The 5-Band Architecture Overview

```
Band 1 (Edge Ingress & Gateway) : .NET 8 LTS Gateway (:8085) — Webhook HMAC, Multi-Tenant Stream Ingress, Proxy
Band 2 (Connectors & Ingestion) : Ingest Engine — SharePoint/OneDrive, Google Drive, Confluence, S3, Web Crawl
Band 3 (Intelligence & RAG)    : Python Core (:8090) — FastMCP Server, Hybrid RAG (bge-m3 + BM25 + RRF), 5-Pool Router
Band 4 (Data & Persistence)     : PostgreSQL 16 + pgvector (:5432) · Qdrant (:6333) · Redis 7 (:6379)
Band 5 (Client & Admin Portals) : React 18 + Vite (:5173 / :3000) — Dual-Profile Org Portal, SHIVAM Admin Console
```

---

## 2. Band-by-Band Responsibilities

### Band 1 — Edge Ingress & Gateway (.NET 8 LTS)
- **Role:** High-concurrency edge frontier isolating Python from raw internet traffic.
- **Key Responsibilities:**
  1. Inbound Webhook validation (HMAC-SHA256) for OneDrive, Google Drive, and custom webhooks.
  2. High-speed multi-tenant file upload stream handling with size caps (50MB) and MIME-type verification.
  3. Tenant API key validation and token-bucket rate limiting.
  4. Reverse-proxy routing to FastAPI core (`/v1/*` -> Python API on port 8090).

### Band 2 — Connectors & Ingestion Layer
- **Role:** Uniform document intake across enterprise repositories.
- **Pre-Configured Enterprise Sources:**
  - **Microsoft OneDrive & SharePoint (Graph API):** Syncs corporate documents, policies, and team libraries.
  - **Google Drive:** Workspace Shared Drives sync via service account credentials.
  - **Atlassian Confluence:** Spaces and pages indexing via Confluence REST API.
  - **AWS S3 / MinIO:** Scanned PDF bundles, contract archives, and compliance exports.
  - **Web Crawler:** Configurable depth crawl with domain allowlisting.

### Band 3 — Intelligence, RAG, & Budget Router (Python Core)
- **Hybrid RAG Engine:**
  - Dense semantic retrieval (`bge-m3` embedding model).
  - Sparse lexical BM25 token matching with suffix-stemming.
  - Reciprocal Rank Fusion (RRF) with \( k = 60 \).
  - Cross-encoder reranker (`bge-reranker-v2-m3`).
- **Dual Operational Profiles:**
  - **Legal Advisor Mode:** Ingests Constitution of India, statutes, and landmark Supreme Court case law; enforces exact Article and Section citations (`[Article 21]`, `[Article 14]`).
  - **Enterprise Corporate Mode:** Ingests company handbooks, travel per diems, SOPs, and contracts; enforces document, page, and paragraph citations.
- **Refusal Policy Gate:**
  - If evidence confidence score < 0.25, the engine refuses with: *"I could not find sufficient evidence in your organization's documents."*
- **5-Pool Dynamic AI Router:**
  - Request tiering: `ultra-fast`, `balanced`, `high-reasoning`, `economy`, `offline`.
  - Monthly budget and hard cap enforcement per model and tenant.
  - Automatic fallback choreography to the next affordable tier.

### Band 4 — Data & Persistence
- **PostgreSQL 16 + pgvector:** Primary relational store with vector embeddings and multi-tenant schema isolation.
- **Qdrant:** Per-tenant vector collection isolation for high-QPS search.
- **Redis 7:** Token-bucket rate limiting and distributed query cache.

### Band 5 — Modern Client & Admin Portals (React + Vite)
- **Client Org Portal:**
  - White-label branded workspace.
  - Interactive Operational Profile toggle (Legal Advisor vs Enterprise Corporate).
  - Clickable citation cards linking to exact page, block, and snippet.
  - Voice dictation (STT) and text-to-speech (TTS) playback.
  - Scope selectors (Org-Wide, Legal Team, HR, Engineering).
- **SHIVAM Admin Console:**
  - Tenant provisioning and quota allocation.
  - Enterprise Connectors hub (OneDrive, GDrive, Confluence, S3).
  - Evals Gate dashboard with live faithfulness, recall, and refusal metrics.
  - LLM registry and monthly spend dials.

---

## 3. Adopt vs. Build Decision Matrix

| Capability | Decision | Adopted Component | License | Why Adopted vs Built |
|---|---|---|---|---|
| **Deep-Doc RAG Engine** | **Adopt (Anchor)** | RagFlow / bge-m3 | Apache-2.0 / MIT | Proven OCR, table extraction, and embedding model. |
| **Edge Ingress Gateway** | **Build (.NET 8)** | ASP.NET Core LTS | MIT | Asynchronous socket handling, zero-alloc spans, enterprise crypto. |
| **5-Pool AI Router** | **Build (Python)** | Custom `engine.py` | Proprietary (Ours) | Fleet-wide replacement for LiteLLM; monthly caps + fallback choreography. |
| **Enterprise Connectors**| **Build (Python)** | Custom connector suite | Proprietary (Ours) | Graph, GDrive, Confluence, S3 unified interface. |
| **Guardrails Suite** | **Build (Python)** | Custom guardrails | Proprietary (Ours) | DPDP 2023 PII redaction, prompt injection filter, RBAC. |
| **Evals Hard Gate** | **Build (Python)** | Custom `run_evals.py` | Proprietary (Ours) | Automated release-blocking gate on golden datasets. |
| **Client & Admin Portals**| **Build (React)**| React 18 + Vite | Proprietary (Ours) | White-label UI, citation cards, live connector config. |
