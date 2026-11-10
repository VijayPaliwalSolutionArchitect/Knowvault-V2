# KnowVault V2 — Installation Guide

> **Author:** Vijay Paliwal — SHIVAM ITCS
> This guide installs the full **local, private** KnowVault stack: FastAPI backend,
> PostgreSQL, Ollama `qwen2.5`, and the React frontend — all on one machine.

> ⏱️ **Time:** ~10–15 minutes on a clean machine.

---

## 1. Prerequisites

| Requirement | Version | Why |
|-------------|---------|-----|
| **Python** | **3.11+** | FastAPI, `async`/`dataclass` features, psycopg3 |
| **Node.js + npm** | **18+** | Vite build toolchain for the React frontend |
| **PostgreSQL** | **16+** | Shared-schema multi-tenancy; `uuid-ossp` + `pg_trgm` extensions |
| **Ollama** | 0.1.x+ | Local LLM + embeddings for the default privacy-first mode |

Verify from a terminal:

```bash
python --version        # 3.11.x
node --version          # v18.x or newer
npm --version
psql --version          # psql (PostgreSQL) 16.x or newer
ollama --version        # if not installed, see below
```

**If Ollama isn't installed** the app still boots in local mode but returns
LLM errors on chat until it is. On Windows / macOS / Linux:

```bash
# macOS / Linux
curl -fsSL https://ollama.com/install.sh | sh

# Windows: download the installer from https://ollama.com/download/windows
# then start the Ollama tray application before continuing.
```

> **Windows note:** the shell examples below use POSIX syntax (`source`,
> `cp`, `psql -f`). On Windows use the matching cmd/PowerShell (or git-bash)
> equivalents: `.venv\Scripts\activate`, `copy .env.example .env`.

---

## 2. Clone the Repository

```bash
git clone https://github.com/SHIVAM-ITCS/KnowVault.git
cd KnowVault
```

> 🔒 The `README.md`, this guide, and all docs are written by **Vijay Paliwal,
> SHIVAM ITCS**. All rights reserved — do not redistribute without permission.

---

## 3. Backend — Virtual Environment & Dependencies

```bash
# create + activate a venv (keep dependencies isolated)
python -m venv .venv

# activate
source .venv/bin/activate        # Linux / macOS / git-bash
# .venv\Scripts\activate        # Windows cmd
# .venv\Scripts\Activate.ps1    # Windows PowerShell
```

Install the backend requirements:

```bash
pip install -r backend/requirements.txt
```

This installs FastAPI, an ASGI server (`uvicorn`), `psycopg[binary]`,
`httpx`, `numpy`, `pydantic`, and related deps.

---

## 4. Database — Create & Migrate

Connect to PostgreSQL as a superuser-capable role (often `postgres`):

```bash
# create the database
psql -U postgres -c "CREATE DATABASE knowvault;"
# or, if pg tools are on PATH as your OS user:
createdb knowvault
```

Apply the schema (tables **and** seed tenants):

```bash
psql -U postgres -d knowvault -f db/schema.sql
```

What `db/schema.sql` creates:

- Extensions: `pg_trgm`, `uuid-ossp`.
- Tables: `tenants`, `users`, `documents`, `chunks`, `conversations`,
  `messages`, `webhook_events`, `usage_log`.
- Indexes on every tenant-scoped/frequently-joined column.
- **Seed tenants:** `supreme-legal` (Constitution + case-law legal demo) and
  `mehta-law` (firm white-label workspace).

Verify:

```bash
psql -U postgres -d knowvault -c "\dt"
psql -U postgres -d knowvault -c "SELECT slug, name, legal_mode FROM tenants;"
```

You should see the two seed tenants.

---

## 5. Configuration — `.env`

The whole app is `.env`-driven. Copy the annotated example and edit it:

```bash
cp .env.example .env
```

Then edit `.env` with your real values. **Minimum required edits:**

| Key | Set to |
|-----|--------|
| `DATABASE_URL` | your Postgres DSN, e.g. `postgresql://postgres:yourpass@localhost:5544/knowvault` — **matching the port Postgres actually listens on.** |
| `SECRET_KEY` | a **long random string** (JWT signing). Generate one: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ADMIN_FIRST_EMAIL` / `ADMIN_FIRST_PASSWORD` | the platform superadmin credentials (used by `auth/bootstrap` if bootstrap didn't run from seeds). **Change the defaults in production.** |

The `.env.example` file is fully annotated — read it top to bottom. Notable
defaults you can leave alone for a first run:

| Key | Default | Meaning |
|-----|---------|---------|
| `API_PORT` | `8090` | FastAPI/uvicorn port |
| `WEB_ORIGIN` | `http://localhost:5173` | frontend origin (CORS allow-list) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | where the local LLM lives |
| `LEGAL_MODE_ENABLED` | `True` | turns the V2 legal advisor on |
| `VOICE_ENABLED` | `True` | enables CHAT↔VOICE switch in the UI | 

---

## 5.1 Configuring the Database URL in `.env`

Find the line in `.env` (copied from `.env.example`):

```dotenv
DATABASE_URL="postgresql://aurora@localhost:5544/knowvault"
```

Replace it with a URL that matches **your** Postgres user, password, host, and
**the port your Postgres server runs on** (it may not be `5544`):

```dotenv
DATABASE_URL="postgresql://postgres:mysecret@localhost:5432/knowvault"
```

The user must have been granted rights to `knowvault` and to create the
`pg_trgm` / `uuid-ossp` extensions (typically the cluster superuser).

---

## 6. Pull the LLM Model

Ollama serves both generation and embeddings locally. Pull the default model:

```bash
ollama pull qwen2.5
```

Confirm it's available:

```bash
ollama list
# qwen2.5:latest  ~7.6B ...
```

Make sure Ollama is **running** (`ollama serve` in one terminal, or the tray app
on Windows/macOS). From the app it's reached at `OLLAMA_BASE_URL`
(default `http://localhost:11434`).

---

## 7. Run the Backend API

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8090 --reload
```

Expected output ends with something like:

```
INFO:     Uvicorn running on http://0.0.0.0:8090
INFO:     Application startup complete.
```

Leave **this terminal running** (call it *Terminal 1 / Backend*).

Smoke-test the API root:

```bash
curl -s http://localhost:8090/docs | head -5          # Swagger UI is reachable
```

---

## 8. Frontend — Install & Run

In a **second terminal** (*Terminal 2 / Frontend*):

```bash
cd frontend
npm install
npm run dev
```

Vite prints the dev URL — open **http://localhost:5173**.

> **Vite proxy:** the frontend dev server proxies `/api` to `http://localhost:8090`
> so the browser only ever talks to `:5173`. If you changed `API_PORT`, update the
> proxy target in `frontend/vite.config.js` accordingly.

---

## 9. First Login

1. Open **http://localhost:5173**.
2. If no superadmin exists yet, the app offers a **bootstrap** screen — use the
   `ADMIN_FIRST_EMAIL` / `ADMIN_FIRST_PASSWORD` from `.env`, or call
   `POST /api/v1/auth/bootstrap`.
3. Log in → you land on the platform; open the **`supreme-legal`** demo tenant.
4. Try a legal question in **CHAT**, then flip to **VOICE** (allow mic access).
5. Explore the **Admin panel**: tenants, documents, branding, legal-mode toggle.

See [`docs/ADMIN-GUIDE.md`](./ADMIN-GUIDE.md) and
[`docs/RUNNING.md`](./RUNNING.md) for the full walkthrough.

---

## 10. Troubleshooting

| Symptom | Fix |
|---------|-----|
| `from psycopg.rows import dict_row` — build error | `pip install "psycopg[binary]"` and make sure the venv is active. |
| `connection refused` to `:5544` | Postgres isn't running, or runs on a different port; fix `DATABASE_URL`. |
| `Extension "pg_trgm" is not available` | Run `db/schema.sql` as a user with `SUPERUSER` (or who owns the DB). |
| `connection to server at "localhost" failed` | Start the Postgres service and check the port. |
| Chat returns an LLM error | Confirm Ollama is running and `ollama list` shows `qwen2.5`; check `OLLAMA_BASE_URL`. |
| CORS error in browser | `WEB_ORIGIN` in `.env` must equal the origin of the page you're using. |
| Whitespace/quotes around env values | `.env` parser strips quotes automatically (`"..."` safe). |

---

## 11. What's Installed (summary)

| Component | Location / command | Port |
|-----------|--------------------|------|
| Backend (FastAPI) | `uvicorn backend.main:app` | `8090` |
| Frontend (Vite/React) | `cd frontend && npm run dev` | `5173` |
| PostgreSQL | your service (`psql -U postgres`) | configurable |
| Ollama | `ollama serve` / tray | `11434` |

Next: **[`docs/RUNNING.md`](./RUNNING.md)** — starting everything, testing the
chat API with `curl`, and driving voice mode in the browser.

---

*© Vijay Paliwal — SHIVAM ITCS. KnowVault V2. Proprietary flagship demo.*