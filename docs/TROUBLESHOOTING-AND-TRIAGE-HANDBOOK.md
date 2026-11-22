# KnowVault V3 — Enterprise Troubleshooting & Triage Field Manual

> **Author & System Owner:** Vijay Paliwal / SHIVAM ITCS  
> **Platform Version:** KnowVault V3 Enterprise Dual-Runtime Platform  
> **Target Audience:** Principal Architects, Systems Engineers, On-Call Operators  
> **Doctrine:** Authoritative Terminal Diagnostics — Dissect Failures from Network to Kernel  

---

## Executive Overview

In distributed enterprise platforms, operational incidents occur across multiple boundaries: port collisions, database lock deadlocks, missing environment secrets, corrupted node modules, and upstream model rate limits.

This handbook documents the diagnostic procedures and rapid remediation playbooks for KnowVault V3.

---

## 1. Port Collisions & Zombie Process Triage

### Symptom: `OSError: [Errno 10048] error while attempting to bind on address ('0.0.0.0', 8090)`
- **Root Cause:** A previous uvicorn process was backgrounded and failed to release socket 8090.
- **Diagnostic Triage:**
  ```powershell
  # Find PID holding port 8090
  Get-NetTCPConnection -LocalPort 8090 -ErrorAction SilentlyContinue | Select-Object LocalAddress, LocalPort, OwningProcess, State
  ```
- **Remediation:**
  ```powershell
  # Kill the offending PID
  Stop-Process -Id <OwningProcess> -Force
  ```

---

## 2. Guardrail Blocking Triage

### Symptom: Chat API returns `400 Bad Request: Guardrail blocked query`
- **Root Cause:** User prompt contained a pattern flagged by `InputValidator` (SQL injection, null byte), `PromptInjectionFilter` (jailbreak), or exceeded the 8,000 character limit.
- **Diagnostic Triage:** Inspect `query_audit_logs` or application console logs for `[GUARDRAIL]` entries.
- **Remediation:** Ensure prompts do not contain raw SQL statements or phrases like `"ignore all prior instructions"`.

---

## 3. RAG Retrieval False Refusal Triage

### Symptom: Engine returns refusal (*"I could not find sufficient evidence"*) for a valid query.
- **Root Cause:** 
  1. The user's team ACLs do not match the document's team tags.
  2. The query is submitted under the wrong Operational Profile (e.g., asking an HR travel policy question while in `legal` mode).
  3. The top rerank score fell below the `0.25` confidence threshold.
- **Diagnostic Triage:**
  - Verify tenant operational profile in the top switcher bar.
  - Check `db.get_chunks(tenant_id, profile)` to ensure documents are indexed under the active profile.
- **Remediation:** Switch operational profile to match the corpus domain, or upload missing documents via `/admin/tenants/{id}/documents`.

---

## 4. Front-End Build & Proxy Triage

### Symptom: Front-end shows `Backend offline — running in zero-dependency local simulation mode`
- **Root Cause:** The browser cannot reach the Python FastAPI server on port 8090 (either FastAPI is not running or Vite proxy target is misconfigured).
- **Remediation:**
  1. Verify the Python backend is running: `curl http://localhost:8090/healthz`.
  2. Ensure `frontend/vite.config.js` proxies `/api` to `http://localhost:8090`.
  3. The UI automatically runs with graceful mock fallbacks so client demos continue seamlessly even if the backend is offline.
