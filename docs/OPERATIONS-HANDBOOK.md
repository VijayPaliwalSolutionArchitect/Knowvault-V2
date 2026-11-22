# KnowVault V3 — Operations, Testing & Verification Handbook

> **System Owner:** Vijay Paliwal / SHIVAM ITCS  
> **Platform Version:** KnowVault V3 Enterprise Dual-Runtime Platform  
> **Target Environments:** Local Windows 11 Dev, Docker Compose, Linux VPS  
> **Status:** All 24 Pytests Green · 4 Guardrails Passed · Evals Gate Green  

---

## 1. Quick Verification (10-Second Sanity Check)

To verify that the complete KnowVault V3 backend, hybrid retrieval engine, 5-pool budget router, enterprise guardrails, and automated release gates are fully functional, open a terminal in `C:\Vijay-Projects\KnowVault - V2` and execute:

```powershell
python -m pytest tests -q; python -m guardrails.selfcheck; python -m evals.run_evals
```

### Expected Output:
```text
======================= 24 passed in 0.49s ========================
[Guardrails Self-Check] ALL 4 TESTS PASSED OK.
============================================================
KNOWVAULT V3 — EVALS RELEASE GATE REPORT
============================================================
Total Test Queries:      8
Recall@5 Rate:           100.0% (Target: >=80%)
Faithfulness Rate:       100.0% (Target: >=90%)
Refusal Precision:       100.0% (Target: >=90%)
Cross-Tenant Data Leaks: 0 (Target: 0)
Execution Duration:      0.009s
GATE STATUS:             PASSED [READY TO SHIP]
============================================================
```

---

## 2. Test Battery Breakdown

| Test Suite File | Test Count | Scope & Verification Contract |
|---|---|---|
| **`tests/test_api_smoke.py`** | 5 | `/healthz` & `/readyz` probes, multi-tenant CRUD, operational profile switching, chat query response, and refusal. |
| **`tests/test_budget_router.py`** | 4 | 5-pool request classification, spend ledger accumulation, hard cap budget enforcement, and SimLLM deterministic generation. |
| **`tests/test_citation_grounding.py`**| 2 | Verifies that Legal mode emits Article anchors (`Article 21`) and Enterprise mode emits Section anchors (`Section 4.2`). |
| **`tests/test_connectors.py`** | 3 | Configuration registry, live connection probes, and corpus synchronization for OneDrive, GDrive, Confluence, and S3. |
| **`tests/test_evals_gate.py`** | 1 | Evaluates production release gate against the 4 non-negotiable threshold criteria. |
| **`tests/test_guardrails.py`** | 5 | Input validation, adversarial prompt injection filter, DPDP 2023 PII sanitizer (PAN/Aadhaar/SSN), RBAC authorizer, and escalation policy. |
| **`tests/test_retrieval_recall.py`**| 2 | Hybrid BM25 + dense search combination, RRF ranking, and zero-hallucination refusal on out-of-domain queries. |
| **`tests/test_tenant_isolation.py`** | 2 | Acceptance test 1.1: zero cross-tenant chunk leakage; Acceptance test 1.2: team-level ACL boundary enforcement. |

---

## 3. Production Deployment Smoke Test Checklist

Following any container or VPS deployment, execute the 6-step smoke checklist:
1. `GET /health` on Port 8085 (.NET Gateway): Must return 200 OK.
2. `GET /healthz` on Port 8090 (Python API): Must return 200 OK.
3. `POST /api/v1/chat/` with Legal query: Must return grounded answer with verified Article citation chips.
4. `POST /api/v1/chat/` with Negative query: Must return explicit refusal (*"could not find sufficient evidence"*).
5. `POST /api/v1/connectors/test/onedrive`: Must return `{"status": "connected"}`.
6. `GET /api/v1/export/csv?tenant_id=supreme-legal`: Must stream a valid CSV audit file.
