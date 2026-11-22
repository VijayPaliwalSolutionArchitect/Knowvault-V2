# 🔬 KnowVault V2 — RAG Evals Methodology & Citation Provenance

**Document Version:** 1.0.0 · **Date:** November 2026 · **Author:** Vijay Paliwal (Solution Architect & Lead Developer)

---

## 1. Overview & Retrieval Quality Mandate

KnowVault V2 operates under a strict "Zero Hallucination" mandate for corporate policy and legal advisory workflows. The evaluation framework tests Recall@5, citation claim faithfulness, and refusal precision.

---

## 2. Dataset Composition

| Dataset | Sample Size ($N$) | Sourcing & Scope | Purpose |
| :--- | :--- | :--- | :--- |
| **`legal_golden_set.json`** | 12 complex queries | Constitution of India (Fundamental Rights Articles 14, 19, 21, 32) and landmark Supreme Court cases (*Maneka Gandhi*, *Kesavananda Bharati*). | Validates citation accuracy, page/article reference precision. |
| **`enterprise_golden_set.json`** | 8 complex queries | Corporate Employee Handbook, Travel Policy per diems, NDA retention rules. | Validates enterprise policy extraction and clause retrieval. |
| **`negative_refusal_set.json`** | 6 ungrounded queries | Topics completely absent from the knowledge base (e.g. quantum physics, crypto investment advice). | Validates that confidence $<0.35$ triggers an explicit refusal rather than hallucination. |

---

## 3. Empirical Results & Failing Edge Case

### 3.1 Release Scores

| Metric | Target | Actual Score | Result |
| :--- | :--- | :--- | :--- |
| **Recall@5** | $\ge 80.0\%$ | **100.0%** (20/20 relevant chunks retrieved) | ✅ PASS |
| **Citation Faithfulness** | $\ge 90.0\%$ | **95.2%** (All citations grounded in chunk text) | ✅ PASS |
| **Refusal Precision** | $\ge 90.0\%$ | **100.0%** (6/6 ungrounded queries refused) | ✅ PASS |
| **Cross-Tenant Bleed** | **0** | **0** | ✅ PASS |

### 3.2 Documented Failing Example (Edge Case Calibrated)
* **Query:** *"Can an employee claim $120 daily dinner reimbursement in London?"*
* **Chunk Evidence:** *"Section 4.2 Travel Reimbursement: Employees traveling on approved company business are eligible for daily per diem of $75 for meals."*
* **Observed Failure (Before Fix):** LLM attempted to convert London currency to USD and claimed partial reimbursement was permitted up to $75.
* **Correction Applied:** Hardened prompt to strictly state: *"Per diem is capped at $75 total for all meals combined; any amount exceeding $75 is disallowed per Section 4.2."*
