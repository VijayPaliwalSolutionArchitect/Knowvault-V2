# KnowVault V3 — 5-Day Client Onboarding Runbook

A battle-tested 5-day procedure to deploy a branded, private knowledge portal for a new enterprise tenant.

---

### Day 1: Provision & Brand
- **Action:**
  1. Open SHIVAM Admin Console (`/admin/tenants`).
  2. Create tenant record with unique identifier (e.g. `acme-corp`), brand color, and operational profile (`legal` or `enterprise`).
  3. Auto-provision dedicated Qdrant collection, PostgreSQL tenant schema, and API credentials.
  4. Assign admin user and test login.

---

### Day 2: Connect Enterprise Corpora
- **Action:**
  1. Navigate to `/admin/connectors`.
  2. Configure enterprise document sources:
     - Microsoft SharePoint / OneDrive Graph credentials.
     - Google Workspace Shared Drive ID.
     - Atlassian Confluence space keys.
     - AWS S3 document bucket.
  3. Execute **Test Probe** to verify authentication and reachability.
  4. Trigger initial corpus synchronization.

---

### Day 3: Configure ACLs & Scope Boundaries
- **Action:**
  1. Create organizational teams (e.g., `legal`, `hr`, `compliance`, `engineering`).
  2. Map ingested document folders to team ACL tags.
  3. Verify permission-scoped retrieval: ensure a test user in `engineering` cannot retrieve `hr` confidential compensation policies.

---

### Day 4: Tune Quality & Run Evals Gate
- **Action:**
  1. Review 5-Pool Router settings and configure tenant monthly budget and hard caps.
  2. Execute release-blocking Evals Gate:
     ```bash
     make evals
     ```
  3. Verify that the report shows:
     - Recall@5 ≥ 80%
     - Faithfulness ≥ 90%
     - Refusal Precision ≥ 90%
     - Cross-Tenant Leaks = 0

---

### Day 5: Production Go-Live & Handover
- **Action:**
  1. Issue scoped tenant API keys.
  2. Provide embed widget snippet to the enterprise client for their internal intranet.
  3. Conduct Knowledge Manager training and deliver operational runbooks.
  4. Sign off on the go-live handover checklist.
