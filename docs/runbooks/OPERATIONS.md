# KnowVault V3 — Daily Operations SOP

Standard Operating Procedures for day-to-day management of KnowVault V3.

---

### 1. Daily Health Checks
1. Check process listeners:
   - Port 8085 (.NET Gateway): `http://localhost:8085/health`
   - Port 8090 (Python Core): `http://localhost:8090/healthz`
2. Check Evals Gate Status:
   - Run `make evals` or check `/admin/evals` in the Admin Console.
   - Confirm Recall ≥ 80%, Faithfulness ≥ 90%, and 0 cross-tenant leaks.

---

### 2. Spend & Budget Ledger Monitoring
1. Open SHIVAM Admin Console at `/admin`.
2. Inspect tenant spend vs. monthly caps.
3. Alert tenant when current spend reaches 80% of monthly budget cap.
