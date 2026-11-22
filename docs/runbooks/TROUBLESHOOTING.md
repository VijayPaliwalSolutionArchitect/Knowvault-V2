# KnowVault V3 — Incident Response & Troubleshooting Playbook

Rapid remediation guides for production operational alerts.

---

### Alert: Cross-Tenant Chunk Leak Detected
- **Severity:** P0 (Immediate Isolation Emergency).
- **Procedure:**
  1. Freeze external ingress by stopping the .NET Gateway.
  2. Inspect query logs in `query_audit_logs`.
  3. Verify database query partition clause `WHERE tenant_id = ?`.
  4. Run acceptance test `python -m pytest tests/test_tenant_isolation.py -v`.
  5. Do not resume public traffic until the isolation test suite is 100% green.

---

### Alert: Model Quota / Budget Hard Cap Exceeded
- **Severity:** P2 (Graceful Degradation).
- **Procedure:**
  1. The 5-Pool Router automatically choreographs fallback to the next available tier.
  2. If all cloud models breach caps, traffic falls back to unmetered local `local/qwen2.5`.
  3. To adjust budget caps, update tenant record via `/api/v1/tenants/{id}` or via `/admin/tenants`.
