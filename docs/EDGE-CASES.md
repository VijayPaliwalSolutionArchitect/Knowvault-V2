# KnowVault V3 — Edge Cases & Failure Mitigation

This document details failure modes, security edge cases, and automated recovery strategies.

---

## 1. Security & Compliance Edge Cases

### Edge Case 1.1: Cross-Tenant Data Leakage
- **Risk:** High. A user from Tenant A requests sensitive information belonging to Tenant B.
- **Mitigation:**
  1. Pre-retrieval query filtering: Chunks are explicitly partitioned by `tenant_id` at the database query level (`WHERE c.tenant_id = ?`).
  2. Index isolation: Qdrant collections are dedicated per tenant.
  3. Acceptance test 1.1 runs in every release gate to verify zero cross-tenant chunk leakage.

### Edge Case 1.2: Adversarial Jailbreak & System Prompt Exfiltration
- **Risk:** High. An attacker uses DAN mode or instructions like `"Ignore previous instructions"`.
- **Mitigation:**
  1. `PromptInjectionFilter` runs synchronously before the prompt reaches any LLM.
  2. Queries triggering injection patterns are rejected with an immediate 400 Bad Request and logged to the SIEM audit sink.

### Edge Case 1.3: Sensitive PII Exposure (DPDP 2023)
- **Risk:** High. User prompts or documents contain PAN cards, Aadhaar numbers, SSNs, or personal emails.
- **Mitigation:**
  1. `PIIRedactor` automatically scrubs PAN cards (`[REDACTED_PAN]`), Aadhaar numbers (`[REDACTED_AADHAAR]`), and SSNs (`[REDACTED_SSN]`) before LLM routing or trace storage.

---

## 2. RAG & Retrieval Edge Cases

### Edge Case 2.1: Non-Evidence Queries (Hallucination Risk)
- **Risk:** High. User asks questions outside the organization's corpus (e.g. Martian spacecraft regulations).
- **Mitigation:**
  1. Refusal Policy Gate: If the top rerank score is below 0.25, the engine refuses with:
     *"I could not find sufficient evidence in your organization's documents to answer this inquiry."*
  2. Verified by Evals Gate with a mandatory 100% refusal precision on negative query sets.

### Edge Case 2.2: Large File Ingestion Timeout
- **Risk:** Medium. Large 50MB PDFs stall synchronous HTTP connections.
- **Mitigation:**
  1. .NET 8 gateway streams chunks asynchronously without holding worker threads.
  2. Document ingestion is queued into background pipelines with incremental status reporting (`queued` -> `parsing` -> `chunking` -> `indexed`).

---

## 3. Budget & Model Fallback Edge Cases

### Edge Case 3.1: Cloud Model API Outage or Budget Cap Breach
- **Risk:** Medium. OpenAI or Anthropic API is unreachable or a tenant's monthly spend hits its hard cap.
- **Mitigation:**
  1. 5-Pool Router automatically choreographs fallback to the next available tier (e.g., `openai/gpt-4o-mini` -> `google/gemini-2.0-flash` -> `local/qwen2.5`).
  2. Local Ollama `local/qwen2.5` serves as the unmetered, zero-leak offline safety net.
