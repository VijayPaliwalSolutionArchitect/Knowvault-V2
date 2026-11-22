# KnowVault V3 — API Specification Reference

Comprehensive API reference for the .NET 8 Edge Gateway, FastAPI Core, and FastMCP Server.

---

## 1. Network & Ports Matrix

| Service | Port | Runtime | Description |
|---|---|---|---|
| `gateway-dotnet` | `8085` | .NET 8 ASP.NET Core LTS | Edge Ingress, HMAC Webhook Validation, File Upload Proxy |
| `api` | `8090` | Python 3.11+ / FastAPI | Core Hybrid RAG, 5-Pool Router, Multi-Tenant Auth, Sessions |
| `web` | `5173` / `3000` | React 18 / Vite | Org Portal & SHIVAM Admin Console |
| `postgres` | `5432` | PostgreSQL 16 + pgvector | Relational State & Vector Embeddings |
| `qdrant` | `6333` | Qdrant v1.12.4 | Multi-Tenant Isolated Vector Collections |
| `redis` | `6379` | Redis 7.4 Alpine | Rate-Limiting & Query Cache |

---

## 2. Core REST API Endpoints

### 2.1 Health & Liveness
- **`GET /healthz`**: Returns process health and simulation status.
- **`GET /readyz`**: Returns readiness of database, RAG engine, router, and guardrails.

### 2.2 Conversational RAG Q&A
- **`POST /api/v1/chat/`**
  - **Request Body:**
    ```json
    {
      "tenant_id": "supreme-legal",
      "user_id": "usr-01",
      "user_role": "member",
      "user_teams": ["legal", "general"],
      "message": "What is guaranteed under Article 21?",
      "operational_profile": "legal",
      "scope": "all"
    }
    ```
  - **Response Body:**
    ```json
    {
      "answer": "Under Article 21 of the Constitution of India, protection of life and personal liberty is guaranteed...",
      "citations": [
        {
          "id": "cit-l1",
          "doc_id": "doc-legal-const",
          "doc_title": "Constitution of India",
          "section_reference": "Article 21",
          "page_number": 12,
          "snippet": "No person shall be deprived of his life or personal liberty except according to procedure established by law.",
          "score": 0.94,
          "verified": true
        }
      ],
      "operational_profile": "legal",
      "refused": false,
      "model_used": "local/qwen2.5",
      "cost_usd": 0.0,
      "latency_ms": 38.2,
      "trace_id": "trc-a1b2c3d4",
      "claims_verified": true
    }
    ```

### 2.3 Document Ingestion & Management
- **`GET /api/v1/documents/?tenant_id={id}`**: Lists all documents and ingestion statuses.
- **`POST /api/v1/documents/upload`**: Multipart file upload with tenant ID and operational profile.
- **`DELETE /api/v1/documents/{doc_id}?tenant_id={id}`**: Deletes document and cascades chunk purge.

### 2.4 Enterprise Connectors Hub
- **`GET /api/v1/connectors/?tenant_id={id}`**: Returns connector configs for OneDrive, GDrive, Confluence, and S3.
- **`POST /api/v1/connectors/update?tenant_id={id}`**: Updates credentials/settings for a specific connector.
- **`POST /api/v1/connectors/test/{connector_type}?tenant_id={id}`**: Executes live connectivity probe.
- **`POST /api/v1/connectors/sync/{connector_type}?tenant_id={id}`**: Triggers immediate corpus sync into RAG store.

### 2.5 SHIVAM Admin & Evals
- **`GET /api/v1/admin/metrics`**: Platform tenant count, total USD spend, and pipeline health.
- **`GET /api/v1/admin/models`**: 5-pool model registry and live spend ledger.
- **`GET /api/v1/admin/audit-logs`**: Query audit trail with timestamps, latency, and costs.
- **`GET /api/v1/export/csv?tenant_id={id}`**: Downloads full compliance audit log in CSV format.

---

## 3. FastMCP Tool Specifications

- **`search_knowledge_base(query, tenant_id, operational_profile)`**: Performs hybrid search and returns citations.
- **`get_document_provenance(doc_id, tenant_id)`**: Retrieves all chunk positions and page numbers for a document.
- **`verify_citation(claim_text, citation_text)`**: Performs claim overlap verification to ensure factual grounding.
