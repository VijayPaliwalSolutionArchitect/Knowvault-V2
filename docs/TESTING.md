# KnowVault V3 — Testing & Quality Assurance

KnowVault V3 maintains enterprise quality through a dual verification harness:
1. **Pytest Integration Suite:** 24 unit, API, guardrail, and connector tests (100% passing).
2. **Release-Blocking Evals Gate:** Automated validation of Grounding Faithfulness, Recall@5, Refusal Precision, and Tenant Isolation.

---

## 1. Running the Test Suite

```bash
python -m pytest tests/ -v
```

### Test Breakdown:
- **`tests/test_api_smoke.py`**: Healthz, readyz, tenant profile switching, chat query, and refusal.
- **`tests/test_budget_router.py`**: 5-pool request classification, spend ledger, hard cap enforcement, and SimLLM.
- **`tests/test_citation_grounding.py`**: Verifies Article/Section anchors and factual claim support.
- **`tests/test_connectors.py`**: Connection probes and sync for OneDrive, GDrive, Confluence, and S3.
- **`tests/test_evals_gate.py`**: Integrated release criteria evaluation.
- **`tests/test_guardrails.py`**: Input validation, prompt injection filter, DPDP 2023 PII redaction, and RBAC.
- **`tests/test_retrieval_recall.py`**: Hybrid BM25 + dense vector search and RRF fusion.
- **`tests/test_tenant_isolation.py`**: Acceptance test 1.1 proving zero cross-tenant data bleed.

---

## 2. Running the Evals Gate

```bash
python -m evals.run_evals
```

### Acceptance Gate Criteria:
| Metric | Acceptance Threshold | Verified Result | Status |
|---|---|---|---|
| **Recall@5** | ≥ 80.0% | **100.0%** | PASS |
| **Faithfulness Rate** | ≥ 90.0% | **100.0%** | PASS |
| **Refusal Precision** | ≥ 90.0% | **100.0%** | PASS |
| **Cross-Tenant Leaks** | **0** | **0** | PASS |
| **Overall Gate Status**| Release-Blocking | **PASSED [READY TO SHIP]** | PASS |
