# KnowVault V3 — Capabilities, Features & Front-End Architecture

> **System Owner:** Vijay Paliwal / SHIVAM ITCS  
> **Platform Version:** KnowVault V3 Enterprise Dual-Runtime Platform  
> **Documentation Scope:** Complete Functional Breakdown, Security Gates, Dual Operational Profiles, and UI/UX Architecture  

---

## 1. Executive Capability Overview

KnowVault V3 solves the central enterprise challenge in knowledge retrieval: **delivering private, multi-tenant RAG portals with hard source provenance, zero hallucination on ungrounded queries, and selectable domain operational profiles (Supreme Legal Advisor vs. Enterprise Corporate Knowledge Vault).**

```mermaid
flowchart TB
    subgraph Users["Enterprise Surfaces"]
        U1["Desktop Web Portal\n(React 18 / Vite / Tailwind)"]
        U2["Embeddable Chat Widget\n(Zero-Iframe Script)"]
        U3["Voice Ingress\n(Web Speech STT / Audio Synthesis)"]
    end

    subgraph Security["Band 1: Edge & Guardrails"]
        GW[".NET 8 Edge Gateway\n(Port 8085 — HMAC-SHA256, Stream Proxy)"]
        GR["Enterprise Guardrails Suite\n(PII DPDP 2023, Injection, RBAC)"]
    end

    subgraph Intelligence["Band 3: Intelligence Kernel"]
        PR["Operational Profile Switcher\n(Legal Advisor vs Enterprise Corporate)"]
        RAG["Hybrid RAG Engine\n(Dense bge-m3 + Sparse BM25 + RRF)"]
        REF["Refusal Policy Gate\n(Confidence < 0.25 -> Zero Hallucination)"]
        BR["5-Pool AI Budget Router\n(Ultra-Fast, Balanced, Reasoning, Economy, Offline)"]
        CIT["Citation Provenance Verifier\n(Article/Section Page Anchors)"]
    end

    subgraph Connectors["Band 2: Enterprise Ingest Connectors"]
        C1["Microsoft OneDrive / SharePoint"]
        C2["Google Drive Workspace"]
        C3["Atlassian Confluence"]
        C4["AWS S3 / MinIO Storage"]
    end

    subgraph Data["Band 4: Enterprise Data Spine"]
        PG["PostgreSQL 16 + pgvector"]
        QD["Qdrant Vector DB"]
        RD["Redis 7 Distributed Cache"]
    end

    Users --> GW --> GR --> PR
    PR --> RAG
    Connectors --> PG & QD
    RAG --> QD & PG
    RAG --> REF
    REF -->|Evidence Exists| CIT --> BR
    REF -->|Insufficient Evidence| Users
    BR --> Users
```

---

## 2. Dual Operational Profiles

### 2.1 ⚖️ Supreme Legal Advisor Mode
- **Target Audience:** Law firms, corporate legal counsels, compliance officers, and judiciary desks.
- **Corpus Ingested:** Constitution of India (Fundamental Rights, Directive Principles, Writs), statutory codes, and landmark Supreme Court case law (*Kesavananda Bharati*, *Maneka Gandhi*, *Minerva Mills*).
- **Evidentiary Anchors:** Citations cite exact **Article numbers**, **Sections**, and **Court Precedents** (`[Article 21]`, `[Article 14]`, `[Article 32]`).
- **Faithfulness Enforcement:** Factual claims without verified statutory backing trigger the citation verifier guardrail.

### 2.2 🏢 Enterprise Corporate Knowledge Vault Mode
- **Target Audience:** Enterprise employees, knowledge managers, HR leads, and engineering teams.
- **Corpus Ingested:** Employee handbooks, travel per diem policies, cybersecurity SOPs, procurement standards, and master services agreements (MSAs).
- **Evidentiary Anchors:** Citations cite **Document Name**, **Section/Subsection**, **Page Number**, and **Block ID** (`[Section 4.2, p. 15]`).
- **Permission-Scoped Retrieval:** Candidate search space is strictly filtered by team ACLs (*legal*, *hr*, *engineering*, *executive*).

---

## 3. The 5-Band Architecture Breakdown

| Band | Service & Runtime | Port | Enterprise Purpose |
|---|---|---|---|
| **Band 1 (Edge Ingress)** | `gateway-dotnet` (.NET 8 C#) | `8085` | Inbound webhook HMAC-SHA256 validation, 50MB file upload streaming, rate limiting, and reverse proxying to Python core. |
| **Band 2 (Connectors)** | `services/connectors` (Python) | Internal | Scaffolding and sync services for OneDrive/SharePoint, Google Drive, Confluence, and AWS S3. |
| **Band 3 (Core Intelligence)** | `api` (Python 3.11+ / FastAPI) | `8090` | Hybrid RAG, 5-Pool AI Router, FastMCP tool server, and session management. |
| **Band 4 (Data Spine)** | `postgres`, `qdrant`, `redis` | `5432` / `6333` / `6379` | Multi-tenant relational state, isolated vector collections, and query caching. |
| **Band 5 (Client Surfaces)** | `frontend` (React 18 / Vite) | `5173` / `3000` | Client Org Portal with profile switcher and SHIVAM Admin Console with Connectors Hub and Evals dashboard. |

---

## 4. UI/UX Pro Design System & Front-End Architecture

The frontend (`frontend/`) is engineered with modern responsive layout primitives:
1. **Dynamic Brand Theming:** Reads tenant brand colors (`#1e3a8a` for Supreme Legal, `#0284c7` for Acme Corp) and dynamically injects CSS root tokens.
2. **Interactive Provenance Drawer:** Clicking any citation chip opens a modal displaying the exact verified document title, page number, confidence percentage, and highlighted source excerpt.
3. **Voice Audio Loop:** Built-in SpeechSynthesis and Web Speech API dictation with graceful fallback on unsupported browsers.
4. **Compliance Audit Export:** One-click export of verified Q&A conversation transcripts into structured JSON or CSV format.
