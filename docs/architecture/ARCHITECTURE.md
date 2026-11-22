# KnowVault V3 — Architecture Blueprint & Core Invariants

> **Author:** Vijay Paliwal / SHIVAM ITCS  
> **Platform Version:** KnowVault V3 Enterprise Dual-Runtime Platform  

---

## 1. Core Architectural Invariants

Every design decision in KnowVault V3 adheres to 5 strict engineering invariants:

1. **Adopt-Before-Build Doctrine:** Deep document parsing, OCR, and embedding models are adopted from verified open-source anchors (`RagFlow`, `bge-m3`, `bge-reranker-v2-m3`). Our code is the thin, audited glue that provides multi-tenant isolation, operational profile toggles, and compliance guardrails.
2. **Dual-Runtime Separation:** High-concurrency socket handling and webhook validation are handled at the edge in compiled **C# (.NET 8 LTS)**; complex semantic reasoning, RAG chunking, and AI budget routing reside in **Python 3.11+**.
3. **Strict Citation Provenance:** Every factual claim must link to a clickable citation chip containing the exact source document ID, page number, and snippet. No unsubstantiated factual statements are emitted.
4. **Hard Refusal over Hallucination:** When candidate evidence fails to meet the $0.25$ confidence threshold, the engine explicitly refuses to answer.
5. **Zero Cross-Tenant Bleed:** Multi-tenancy is enforced at the database query filter and vector collection boundary before scoring.
