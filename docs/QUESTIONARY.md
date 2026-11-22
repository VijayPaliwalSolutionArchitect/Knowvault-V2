# KnowVault V3 — Comprehensive Architectural Questionary

> **Author:** Vijay Paliwal / SHIVAM ITCS  
> **Platform:** KnowVault V3 Enterprise Dual-Runtime Platform  
> **Purpose:** Authoritative reference for technical reviews, client demonstrations, and principal architect evaluations.  

---

## Section A: Product & Business Domain

#### Q1. What is KnowVault V3?
KnowVault V3 is a white-label, multi-tenant enterprise RAG platform delivering secure, private knowledge portals and specialized AI legal advisors. It unifies high-performance C# (.NET 8 LTS) edge ingress with Python Hybrid RAG, an automated release-blocking Evals Gate, enterprise connectors (OneDrive, GDrive, Confluence, S3), and a modern React 18 + Vite web portal.

#### Q2. What core enterprise problem does KnowVault V3 solve?
Enterprises and legal firms distrust standard LLM chatbots because of:
1. **Hallucination:** Ungrounded models fabricate plausible-sounding statutory articles, case citations, or internal policy details.
2. **Data Leakage:** Confidential corporate data or legal case files leak across organizational boundaries in multi-tenant environments.
3. **Compliance Exposure:** PII (PAN cards, Aadhaar numbers, SSNs) is sent into cloud models in violation of data protection acts.
KnowVault V3 solves these problems with **strict citation provenance, an automated Refusal Policy Gate (< 0.25 confidence floor), zero-leak tenant isolation, and DPDP 2023 compliant PII redaction**.

#### Q3. What are the two operational profiles?
- **Legal Advisor Mode:** Geared for law firms and compliance teams; indexes the Constitution of India, statutes, and Supreme Court case law with exact Article citations.
- **Enterprise Corporate Mode:** Geared for enterprise employees; indexes corporate handbooks, travel per diems, SOPs, and contracts with page/section citations and team-level ACLs.

---

## Section B: Dual-Runtime Architecture (.NET 8 + Python)

#### Q4. Why does KnowVault V3 use both .NET 8 and Python?
- **.NET 8 at the Edge (Band 1):** Provides near-zero latency, non-allocating memory primitives (`Span<T>`), constant-time cryptographic HMAC verification, and asynchronous socket streaming for high-speed file uploads without GIL or garbage collection pauses.
- **Python in the Intelligence Core (Band 3):** Powers hybrid RAG, BM25 tokenization, reciprocal rank fusion, FastMCP tools, and the 5-pool AI budget router, taking full advantage of the modern Python AI ecosystem.

#### Q5. How do the .NET 8 Gateway and Python FastAPI communicate?
The .NET 8 Gateway acts as an enterprise reverse proxy forwarding validated webhooks and uploaded multipart streams to the Python FastAPI core (`http://localhost:8090`) with authenticated internal tokens (`X-Gateway-Token`).

---

## Section C: Hybrid Retrieval & RAG

#### Q6. What embedding and reranking models are used?
- **Embedding Model:** BAAI `bge-m3` (1024-dimensional dense vectors + sparse lexical weights).
- **Reranker Model:** BAAI `bge-reranker-v2-m3` cross-encoder for final high-precision candidate scoring.

#### Q7. Why is Reciprocal Rank Fusion (RRF) used?
Dense vector similarity scores (cosine distance $0.0 \dots 1.0$) and sparse keyword scores (BM25 log-odds) operate on fundamentally different distributions. RRF combines rankings using scale-invariant rank positions ($k=60$):
$$RRF(d) = \frac{1}{60 + r_{dense}(d)} + \frac{1}{60 + r_{bm25}(d)}$$

#### Q8. How does the Refusal Policy Gate operate?
If the top rerank score is below the confidence threshold ($0.25$), the system refuses to answer with:
*"I could not find sufficient evidence in your organization's documents to answer this inquiry."*
This guarantees zero hallucination on ungrounded or out-of-domain queries.

---

## Section D: Security, Guardrails & Multi-Tenancy

#### Q9. How is multi-tenant isolation enforced?
1. **Query-level partition:** Chunks are pre-filtered by `tenant_id` at the database level.
2. **Team ACL scoping:** User team memberships (*legal*, *hr*, *engineering*) are evaluated before candidates are scored.
3. **Dedicated Vector Collections:** Qdrant collections are segregated per tenant.
4. **Acceptance Test 1.1:** An automated test verifies that querying tenant A returns 0 chunks belonging to tenant B under all inputs.

#### Q10. What PII is sanitized under the DPDP 2023 guardrail?
The `PIIRedactor` automatically sanitizes:
- Indian PAN Cards (`[REDACTED_PAN]`)
- Indian Aadhaar Numbers (`[REDACTED_AADHAAR]`)
- US Social Security Numbers (`[REDACTED_SSN]`)
- Personal Email Addresses (`[REDACTED_EMAIL]`)
- Phone Numbers (`[REDACTED_PHONE]`)
