# KnowVault V2 — Production Deployment

> **Author:** Vijay Paliwal — SHIVAM ITCS
> Take KnowVault V2 from a local demo to a production service on a VPS (or a
> Coolify/PaaS node): systemd units, reverse proxy + TLS, environment hardening,
> backups, and scaling.

This guide assumes a **Linux VPS** with systemd, a domain, and both the FastAPI
backend and Ollama running as managed services.

---

## 1. Topology (single node to start)

```
                Internet
                    │  :443 (TLS)
            ┌───────▼────────┐
            │  Caddy / Nginx │  reverse proxy + SSL + h2
            │  vault.example │
            └───────┬────────┘
                    │
         ┌──────────┴───────────┐
         │           localhost   │
         ▼                       ▼
    backend (:8090)          frontend (static build, :4173 or via proxy)
         │
    PostgreSQL (:5544)        Ollama (:11434)
```

- The API and the frontend's static assets live on the same host; Caddy/Nginx
  serves the built React SPA and proxies `/api` to the backend.
- Ollama binds `127.0.0.1` only — never exposed publicly.

---

## 2. Build the Frontend for Production

```bash
cd frontend
npm ci && npm run build          # outputs frontend/dist
```

Serve `frontend/dist` as static files through the proxy. Keep the Vite dev proxy
config for local only; in production the reverse proxy rewrites `/api` to the
backend.

---

## 3. Environment (production `.env`)

Copy `.env.example` → `.env` and harden:

```dotenv
APP_ENV="production"
SECRET_KEY="<generate: python -c 'import secrets; print(secrets.token_urlsafe(64))'>"
DATABASE_URL="postgresql://knowvault_user:<strong>@127.0.0.1:5544/knowvault"
ADMIN_FIRST_PASSWORD="<change immediately, or disable after seeding>"
ACCESS_TOKEN_EXPIRE_MINUTES=60
WEB_ORIGIN="https://vault.example.com"        # not "*"
TRACING_ENABLED=true                            # optional: wire Langfuse/LiteLLM
LLM_PROVIDER="local"
OLLAMA_BASE_URL="http://127.0.0.1:11434"
```

Hardening notes:

- **Never** commit `.env`; `.gitignore` already excludes it.
- Rotate `SECRET_KEY` and webhook secrets; expire access tokens in prod.
- CORS must list your exact origins (trailing slashes and schemes matter).
- Run Postgres on a private/internally-firewalled port (e.g. `5544`, restrict by
  firewall to loopback/internal hosts).
- Bind the uvicorn app through a **reverse proxy that terminates TLS** — never
  expose `:8090` directly.

---

## 4. systemd — Backend (API)

`/etc/systemd/system/knowvault-api.service`:

```ini
[Unit]
Description=KnowVault V2 API (FastAPI)
After=network.target postgresql.service ollama.service
Wants=postgresql.service ollama.service

[Service]
Type=simple
User=knowvault
Group=knowvault
WorkingDirectory=/opt/KnowVault
EnvironmentFile=/opt/KnowVault/.env
ExecStart=/opt/KnowVault/.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8090 --workers 4
Restart=always
RestartSec=3
# hardening
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
ReadWritePaths=/opt/KnowVault/data

[Install]
WantedBy=multi-user.target
```

> Use multiple `--workers` *only* if the RAG vector index is safe to share (it is:
> the local `.npy` index is read-only after build). Keep `--host 127.0.0.1` so only
> the proxy reaches it.

Enable + start:

```bash
sudo cp knowvault-api.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now knowvault-api
sudo systemctl status knowvault-api
```

---

## 5. systemd — Ollama

`/etc/systemd/system/ollama.service`:

```ini
[Unit]
Description=Ollama LLM server (KnowVault)
After=network-online.target

[Service]
Type=simple
User=ollama
Environment="OLLAMA_HOST=127.0.0.1:11434"
Environment="OLLAMA_KEEP_ALIVE=30m"
ExecStart=/usr/local/bin/ollama serve
Restart=always
RestartSec=5
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now ollama
ollama pull qwen2.5          # ensure the model is present
curl -s http://127.0.0.1:11434/api/tags   # sanity check
```

> `OLLAMA_HOST=127.0.0.1` keeps the model server off the network. Bind only
> `127.0.0.1` — the API calls it at `OLLAMA_BASE_URL`.

---

## 6. Reverse Proxy + SSL

### 6.1 Option A — Caddy (auto TLS, zero config)
`/etc/caddy/Caddyfile`:

```caddy
vault.example.com {
    encode zstd gzip
    # SPA static frontend
    root * /opt/KnowVault/frontend/dist
    try_files {path} /index.html

    # SPA + API
    handle /api/* {
        reverse_proxy 127.0.0.1:8090
    }

    # optional: health
    handle /healthz {
        respond 200
    }
}
```

```bash
sudo systemctl reload caddy
```

### 6.2 Option B — Nginx + Let's Encrypt
`/etc/nginx/sites-available/knowvault`:

```nginx
server {
    listen 80;
    server_name vault.example.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name vault.example.com;

    ssl_certificate     /etc/letsencrypt/live/vault.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/vault.example.com/privkey.pem;

    root /opt/KnowVault/frontend/dist;
    index index.html;

    location /api/ {
        proxy_pass http://127.0.0.1:8090;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

```bash
sudo certbot --nginx -d vault.example.com
sudo ln -s /etc/nginx/sites-available/knowvault /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

---

## 7. Scaling Notes

### 7.1 The 50k-chunk threshold
The v0.1 retrieval uses an **in-process numpy vector index** on disk — perfect for
a single node and honest about limits. Beyond roughly **~50k chunks**, swap the
vector backend behind the same `retrieve()` interface:

1. **pgvector (easiest)** — store embeddings as `vector` columns on `chunks`,
   replace `embedding_ref`-based search with an ANN/SQL query. Zero new infra,
   DB-backed, transactional.
2. **Qdrant (high scale)** — a purpose-built vector DB for millions of vectors
   with better recall/latency at scale, but an extra service to operate.

Both keep `chunks`, `documents`, and the `Citation` flow unchanged; only the
retrieval driver changes.

### 7.2 Other scale levers
- **Workers / replicas** — the API is stateless except the local index; scale
  uvicorn workers, or multiple replicas behind the proxy once vector search is
  externalized.
- **PG tuning** — pool sizes (`DB_POOL_MIN/MAX`) under heavy concurrency;
  `pg_trgm` index on `chunks.content` for lexical re-rank.
- **Observability** — enable `TRACING_ENABLED` (Langfuse/LiteLLM) and ship
  `usage_log` to billing.
- **Voice at scale** — v0.1 is browser `web` speech; switch `VOICE_ENGINE` to
  `edge`/`azure`/`elevenlabs` for server-side STT/TTS under load.

---

## 8. Backups

Nightly, encrypted **DB + vector index** snapshots. In `.env`:
`BACKUP_CRON="0 2 * * *"`.

`/etc/systemd/system/knowvault-backup.timer` + `.service`, or a cron entry:

```cron
# crontab: nightly at 02:00
0 2 * * * /opt/KnowVault/scripts/backup.sh >> /var/log/knowvault-backup.log 2>&1
```

`backup.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail
TS=$(date +%Y%m%d-%H%M)
BK=/srv/backups/knowvault
mkdir -p "$BK"

# 1. PostgreSQL logical dump (schema + data)
pg_dump -Fc "postgresql://knowvault_user:****@127.0.0.1:5544/knowvault" \
  -f "$BK/knowvault-$TS.dump"

# 2. Vector index + uploads (filesystem state)
tar -czf "$BK/index-$TS.tgz" -C /opt/KnowVault data/index data/uploads

# 3. Encrypt (age/gpg) and clean old
age -e -r "$AGE_PUBKEY" -o "$BK/knowvault-$TS.dump.age" "$BK/knowvault-$TS.dump"
age -e -r "$AGE_PUBKEY" -o "$BK/index-$TS.tgz.age"   "$BK/index-$TS.tgz"
rm "$BK/knowvault-$TS.dump" "$BK/index-$TS.tgz"

# 4. Rotate: keep 14 daily, 4 weekly
find "$BK" -name '*.age' -mtime +14 -delete
echo "OK $TS"
```

Restore in a drill:
```bash
age -d -i "$AGE_SECKEY" -o knowvault.dump knowvault-$TS.dump.age
pg_restore -d knowvault knowvault.dump
tar -xzf index-$TS.tgz -C /opt/KnowVault
```

> Test restores on a schedule — an untested backup is a theoretical backup.

---

## 9. CORS & Security Recap

| Concern | Production setting |
|---------|--------------------|
| CORS | `WEB_ORIGIN="https://vault.example.com"` (no `*`) |
| TLS | Caddy auto-TLS or Nginx + Certbot |
| API exposure | `--host 127.0.0.1`, only via proxy |
| Vector/DB ports | firewalled; Postgres loopback/internal only |
| Secrecy | few, long secrets, rotated; jailed `SECRET_KEY` |
| Webhooks | per-tenant secret; idempotent by `event_id` |
| LLM privacy | `local` → data stays on host |

---

## 10. Deploy on Coolify / PaaS (quick notes)

On Coolify (Docker-based PaaS):
- **Backend image** — build a Docker image with `python:3.11-slim`, install
  `backend/requirements.txt`, copy `backend/` + `db/`, run uvicorn on `8090`;
  bind environment from Coolify vars (mirror `.env`).
- **Frontend image** — `node:18` build stage → `nginx` serving `frontend/dist`,
  proxying `/api` to the backend service over the Coolify private network.
- **Services** — add **PostgreSQL** and **Ollama** as linked Coolify resources;
  pass `DATABASE_URL` and `OLLAMA_BASE_URL` container-to-container.
- Use a prebuild on a fresh model image if you need a pinned `qwen2.5`; otherwise
  `ollama pull qwen2.5` in the Ollama container's entrypoint.

---

## 11. Go-live Checklist

- [ ] `APP_ENV=production`, `SECRET_KEY` rotated, CORS fixed.
- [ ] systemd: backend API, Ollama both `enabled --now` and healthy.
- [ ] Reverse proxy with **valid TLS**, SPA served, `/api` proxied.
- [ ] Database reachable only on the private port; migration `schema.sql` applied.
- [ ] `ollama list` shows `qwen2.5`; retrieval smoke-tests pass.
- [ ] Backups cron running; a restore drill succeeded once.
- [ ] Health: `curl -s https://vault.example.com/healthz` → `200`.
- [ ] Voice mode works over TLS in the production browser (mic permissions).

---

*© Vijay Paliwal — SHIVAM ITCS. KnowVault V2. Proprietary flagship demo.*