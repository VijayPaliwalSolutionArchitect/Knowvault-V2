# KnowVault V3 — Operational Runbooks

Standard Operating Procedures (SOPs) for maintaining, deploying, and troubleshooting KnowVault V3.

---

## 1. Local Simulation & Verification

KnowVault V3 is designed with a **100% zero-dependency local simulation mode**:

```bash
# 1. Install dependencies
make install

# 2. Run all 24 automated unit and integration tests
make test

# 3. Run release-blocking Evals Gate
make evals

# 4. Launch backend in local simulation mode
make dev

# 5. Launch modern React frontend (in separate terminal)
make dev-web
```

---

## 2. Production Docker Deployment

Deploying the complete multi-container stack with Caddy AutoHTTPS, PostgreSQL 16 + pgvector, Qdrant, Redis, .NET Gateway, and FastAPI:

```bash
# Start all containers in background
docker compose up --build -d

# Check service health
curl http://localhost:8085/health    # .NET Gateway
curl http://localhost:8090/healthz   # Python FastAPI Core

# Stop all containers
docker compose down
```

---

## 3. Database Migration & Seed Procedures

To apply or reset database tables and seed golden datasets:

```bash
make db-init
```

---

## 4. Incident Response: Model Outage Fallback

If an upstream LLM provider experiences an outage:
1. The 5-Pool Router automatically detects failures or budget cap breaches and falls back to the next tier.
2. To force local Ollama execution manually, navigate to `/admin/models` or set `force_model="local/qwen2.5"`.
3. Verify that responses continue to return with `local/qwen2.5` attribution.
