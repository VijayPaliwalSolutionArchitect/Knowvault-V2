# KnowVault V3 — Complete System Architecture & Master Reference

Master reference document synthesizing the 5-band dual-runtime architecture, enterprise connectors, hybrid RAG, guardrails, and evals gate for KnowVault V3.

---

## 1. System Inventory

- **Edge Gateway:** C# (.NET 8 LTS Minimal API, Port 8085)
- **Intelligence Core:** Python 3.11+ / FastAPI (Port 8090)
- **Client Frontend:** React 18 / Vite / Tailwind (Port 5173 / 3000)
- **Database:** PostgreSQL 16 with pgvector + SQLite in-memory fallback
- **Vector Search:** Qdrant v1.12.4
- **Cache & Rate Limiter:** Redis 7.4 Alpine
- **Workflow Automation:** n8n v1.0+
- **Reverse Proxy:** Caddy v2 Alpine with AutoHTTPS

---

## 2. Key Architectural Guarantees

1. **Zero Hallucination:** Enforced via Refusal Policy Gate (< 0.25 confidence).
2. **Zero Cross-Tenant Bleed:** Enforced via multi-tenant query pre-filtering and isolated collections.
3. **Hard Budget Enforcement:** Enforced via 5-Pool dynamic AI router and spend ledger.
4. **DPDP 2023 Compliance:** Enforced via synchronous PII redaction of PAN, Aadhaar, and SSN.
