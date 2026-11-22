# KnowVault V3 — Visual Flowcharts & Architectural Diagrams

```mermaid
flowchart TD
    subgraph Band 1: Edge Ingress [.NET 8 LTS Gateway :8085]
        WH[External Webhooks / Files] -->|HMAC-SHA256 Check| GW[KnowVault Gateway]
        GW -->|Rate Limiting & Auth| RP[Edge Reverse Proxy]
    end

    subgraph Band 3: Python Core [:8090]
        RP -->|Forwarded Query| GP[Guardrail Pipeline]
        GP -->|Input Validation| IV{Valid Input?}
        IV -->|No| BL[Block 400]
        IV -->|Yes| PI{Prompt Injection?}
        PI -->|Yes| BL
        PI -->|No| PII[PII Redactor: SSN/PAN/Aadhaar]
        PII --> HR[Hybrid RAG Engine]
        
        HR --> BM[Sparse Lexical BM25]
        HR --> VE[Dense Vector bge-m3]
        BM --> RRF[Reciprocal Rank Fusion k=60]
        VE --> RRF
        RRF --> RER[Cross-Encoder Reranker]
        
        RER --> RF{Score >= 0.25?}
        RF -->|No| REF[Refusal Gate: Zero Hallucination]
        RF -->|Yes| CIT[Citation Provenance Verifier]
        
        CIT --> ROUTER[5-Pool AI Budget Router]
        ROUTER -->|Budget Check| MODEL[Selected LLM Model]
        MODEL --> ANS[Grounded Answer + Citations]
    end

    subgraph Band 5: Client Surface
        ANS --> UI[Client Org Portal / Admin Console]
        REF --> UI
    end
```

---

## Ingestion & Enterprise Connector Flow

```mermaid
sequenceDiagram
    participant Source as SharePoint / GDrive / S3
    participant Connector as Enterprise Connector
    participant DB as Postgres + pgvector
    participant Router as FastMCP / RAG

    Source->>Connector: Pull updated files / documents
    Connector->>Connector: Parse text & extract metadata (teams, page)
    Connector->>DB: Store Document & Chunks with ACL tags
    DB-->>Connector: Acknowledge indexing
    Connector-->>Router: Notify RAG store updated
    Note over Router: Documents immediately retrievable with permission-scoped isolation
```
