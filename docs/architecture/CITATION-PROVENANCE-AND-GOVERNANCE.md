# KnowVault V3 — Citation Provenance & Governance Framework

> **System Owner:** Vijay Paliwal / SHIVAM ITCS  
> **Component:** Citation Verifier & Governance Broker  

---

## 1. The Provenance Verification Lifecycle

```mermaid
sequenceDiagram
    participant User as Enterprise Requester
    participant Gateway as .NET 8 Edge Gateway
    participant RAG as Hybrid RAG Engine
    participant Guard as Compliance Verifier
    participant Router as 5-Pool Budget Router

    User->>Gateway: Submit Natural Language Query
    Gateway->>RAG: Forward Authenticated Query
    RAG->>RAG: Hybrid Search (BM25 + Dense + RRF)
    RAG->>RAG: Rerank Candidates with bge-reranker-v2-m3
    alt Score < 0.25 (Insufficient Evidence)
        RAG-->>User: Refusal: "Could not find sufficient evidence"
    else Score >= 0.25 (Grounded Evidence Exists)
        RAG->>Router: Execute Model with Evidence Context
        Router-->>Guard: Raw Model Output
        Guard->>Guard: Verify Statutory / Section Anchors
        Guard-->>User: Return Answer + Verified Clickable Citation Cards
    end
```

---

## 2. Citation Schema & Field Contracts

Every citation returned across the REST API and rendered in the frontend complies with the following contract:

```json
{
  "id": "cit-l1",
  "doc_id": "doc-legal-const",
  "doc_title": "Constitution of India - Fundamental Rights",
  "source_type": "file",
  "page_number": 12,
  "section_reference": "Article 21",
  "snippet": "Article 21: Protection of life and personal liberty. No person shall be deprived of his life or personal liberty except according to procedure established by law...",
  "score": 0.9425,
  "verified": true
}
```
