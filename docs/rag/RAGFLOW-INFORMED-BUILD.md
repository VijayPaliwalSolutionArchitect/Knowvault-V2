# KnowVault V3 — Hybrid RAG Architecture & RAGFlow-Informed Build

> **Owner:** Vijay Paliwal / SHIVAM ITCS  
> **Component:** `services/rag` & Hybrid Retrieval Engine  
> **Key References:** BAAI `bge-m3`, `bge-reranker-v2-m3`, RagFlow DeepDoc Ingestion  

---

## 1. Why Hybrid Retrieval Matters

Standard single-vector dense retrieval suffers from 3 critical enterprise failure modes:
1. **Keyword Blindness:** Dense embeddings struggle with specific alphanumeric statutes or article references (e.g. `Article 21`, `Section 4.2`, `INV-2026`).
2. **Context Dilution:** Standard token-based chunkers break legal articles and statutory exceptions across arbitrary boundaries.
3. **Domain Variance:** Corporate travel policies and constitutional law carry vastly different vocabulary densities.

KnowVault V3 solves these challenges using a **Hybrid Retrieval & Rerank Architecture** combining dense embeddings, sparse lexical BM25, Reciprocal Rank Fusion, and cross-encoder reranking.

---

## 2. The 5-Stage Retrieval Pipeline

```
User Query (e.g., "What protections are guaranteed under Article 21?")
  │
  ├─► Stage 1: Permission-Scoped Filtering (Tenant + Team ACL filter)
  │
  ├─► Stage 2: Dual Parallel Retrieval
  │      ├─► Leg A: Dense semantic search (bge-m3 dense proxy)
  │      └─► Leg B: Sparse lexical search (Stemmed BM25 Index)
  │
  ├─► Stage 3: Reciprocal Rank Fusion (RRF with k = 60)
  │      RRF_Score = 1 / (60 + Rank_Dense) + 1 / (60 + Rank_BM25)
  │
  ├─► Stage 4: Cross-Encoder Reranking (bge-reranker-v2-m3)
  │
  └─► Stage 5: Refusal Policy Gate
         ├─► Top Score < 0.25: Explicit Refusal (Zero Hallucination)
         └─► Top Score >= 0.25: Grounded Answer + Clickable Provenance Citations
```

---

## 3. Mathematical Formulation of Reciprocal Rank Fusion (RRF)

$$RRF\_Score(d \in D) = \sum_{m \in M} \frac{1}{k + r_m(d)}$$

Where $k = 60$, $M = \{\text{Dense}, \text{BM25}\}$, and $r_m(d)$ is the 1-based rank of chunk $d$ in system $m$.
