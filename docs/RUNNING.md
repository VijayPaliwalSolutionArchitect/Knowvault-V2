# KnowVault V2 — Running Guide

> **Author:** Vijay Paliwal — SHIVAM ITCS
> Everything you need to run KnowVault V2 day-to-day: which services run on which
> ports, how to start/stop each, how to test the chat API with `curl`, and how to
> drive **voice mode** in the browser.

---

## 1. Ports & Services

| Port | Service | Process / command | Default |
|------|---------|-------------------|---------|
| **8090** | KnowVault **API** (FastAPI) | `uvicorn backend.main:app` | ✓ |
| **5173** | **Frontend** (Vite dev server) | `cd frontend && npm run dev` | ✓ |
| **11434** | **Ollama** (LLM + embeddings) | `ollama serve` / tray app | ✓ |
| **5544*** | **PostgreSQL** | your Postgres service | example |

\* `5544` is the example port in `.env.example`'s `DATABASE_URL`. Use the port
your local PostgreSQL actually listens on (commonly `5432`). Every port is
`.env`-configurable except the Vite dev port (set in `frontend/vite.config.js`).

---

## 2. Starting Everything

### 2.1 PostgreSQL
Already running as a service on your machine for local dev. Verify:

```bash
pg_isready                     # expecting: /tmp:... accepting connections  (or similar)
psql -U postgres -c "SELECT version();"
```

### 2.2 Ollama (the local LLM)
```bash
ollama serve                   # foreground (front room for the demo)
```
or on Windows/macOS, start the **Ollama tray app**. Confirm the model is pulled:

```bash
ollama list                    # qwen2.5:latest present
```

### 2.3 Backend API — Terminal 1
```bash
source .venv/bin/activate      # Windows: .venv\Scripts\activate
uvicorn backend.main:app --host 0.0.0.0 --port 8090 --reload
```

Output tail:
```
INFO:     Uvicorn running on http://0.0.0.0:8090 (Press CTRL+C to quit)
INFO:     Application startup complete.
```

### 2.4 Frontend — Terminal 2
```bash
cd frontend
npm run dev
```
Vite prints the URL, typically **http://localhost:5173**.

> The Vite dev server proxies `/api/*` to `:8090`, so the browser only needs
> `:5173`. Two terminals are all you need for local demo.

---

## 3. Min-Effort Demo Checklist

- [ ] `curl http://localhost:8090` returns a JSON `{...app...}` root.
- [ ] `curl http://localhost:8090/docs` shows the Swagger UI.
- [ ] `http://localhost:5173` loads the React app (no console CORS errors).
- [ ] Login works with the superadmin credentials.
- [ ] CHAT mode answers a tenant question with citation cards.
- [ ] VOICE mode records, answers, and speaks back.

---

## 4. Testing the Chat Endpoint with `curl`

### 4.1 Login → token
```bash
TOKEN=$(curl -s -X POST http://localhost:8090/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"Vijay@shivamitcs.com","password":"change-me"}' \
  | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

echo "$TOKEN"   # a JWT (eyJ...)
```

> Replace the email/password with your seeded superadmin credentials. If no
> superadmin exists yet, bootstrap one first (see [`docs/API.md`](./API.md) §auth).

### 4.2 Ask the legal advisor a question (V2 mode)
```bash
curl -s -X POST http://localhost:8090/api/v1/tenants/supreme-legal/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question":"What does Article 21 of the Constitution guarantee and which landmark case applies?","mode":"chat"}'
```

A legal answer looks like:

```json
{
  "conversation_id": "a1b2c3…",
  "mode": "chat",
  "answer": "Article 21 protects life and personal liberty, and is not limited to mere animal existence…",
  "points": ["…", "…"],
  "citations": [
    {
      "title": "The Constitution of India — Part III",
      "url": "https://legislative.gov.in/…",
      "legal_citation": "Article 21",
      "legal_type": "article",
      "snippet": "No person shall be deprived of his life or personal liberty except according to procedure established by law."
    },
    { "...more citations..." }
  ],
  "grounded": true,
  "gap": "",
  "disclaimer": "*AI-assisted legal reference. Not a substitute for counsel.**"
}
```

**What to inspect:** `citations[]` should be **non-empty and cite real Articles
/case names**, and each entry should map to a chunk in the tenant's corpus.
`grounded:false` or an empty `citations` list when law was asked = the corpus
hasn't ingested the relevant source yet.

### 4.3 Chat on a different tenant + voice mode
```bash
curl -s -X POST http://localhost:8090/api/v1/tenants/mehta-law/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question":"Summarise our latest compliance brief.","mode":"voice","session_key":"demo-session-1"}'
```
`mode:"voice"` records the turn in the same conversation pipeline (used by the
VOICE UI); it does not require a browser.

### 4.4 Non-200 responses to know
- `401` — bad/expired JWT.
- `404` — unknown tenant slug.
- `503` — Ollama unreachable or model not pulled; check `ollama serve` + `ollama list`.

---

## 5. Testing API Auth (bootstrap a superadmin)

If the seed step didn't create a superadmin:

```bash
curl -s -X POST http://localhost:8090/api/v1/auth/bootstrap \
  -H "Content-Type: application/json" \
  -d '{"email":"vijay@shivamitcs.com","password":"change-me","full_name":"Vijay Paliwal"}'
```

Idempotent: a second call returns `400 "Superadmin already exists"`.

---

## 6. Voice Mode in the Browser

**How it works:** v0.1 uses the **Web Speech API** (`SpeechRecognition` for STT,
`SpeechSynthesis` for TTS) built into Chrome/Edge. No server-side speech infra.

### Steps
1. Open **http://localhost:5173**.
2. Log in and open a tenant (e.g. `supreme-legal`).
3. Switch the input mode to **VOICE**.
4. **Allow microphone** when the browser prompts (important — deny blocks STT).
5. Press the mic button, speak a question (e.g. *"What does Article 21 protect?"*),
   release. The browser transcribes → sends a normal `chat` turn with
   `mode:"voice"` → renders citations → speaks the answer aloud.

### Voice settings in `.env`
| Key | Default | Effect |
|-----|---------|--------|
| `VOICE_ENABLED` | `True` | master switch in the server |
| `VOICE_ENGINE` | `web` | `web` (browser) · `edge` · `azure` · `elevenlabs` |
| `VOICE_INPUT_LANG` | `en-IN` | STT language |
| `VOICE_RESPONSE_LANG` | `en-IN` | TTS language |
| `VOICE_RATE` / `VOICE_PITCH` | `1.0` | speed / pitch |

> **Troubleshooting voice:** no mic prompt → check the site permission + that the
> page is **not** loaded over `file://` (must be `localhost:5173`). No audio out →
> ensure `speechSynthesis` isn't muted by the OS.

---

## 7. Stopping

- Backend: `Ctrl+C` in Terminal 1.
- Frontend: `Ctrl+C` in Terminal 2.
- Ollama: close the tray app, or `Ctrl+C` on `ollama serve`.

---

## 8. Quick Verification Matrix

| Check | Command | Expected |
|-------|---------|----------|
| API up | `curl -s http://localhost:8090` | JSON app banner |
| Swagger | `curl -s -o /dev/null -w "%{http_code}" http://localhost:8090/docs` | `200` |
| Ollama | `curl -s http://localhost:11434/api/version` | JSON with version |
| PG | `pg_isready` | accepting connections |
| DB seeded | `psql -d knowvault -tc "SELECT count(*) FROM tenants;"` | `2` |

Next: **[`docs/ADMIN-GUIDE.md`](./ADMIN-GUIDE.md)** — the full admin walkthrough
(tenants, uploads, webhooks, LLM config, white-label branding).

---

*© Vijay Paliwal — SHIVAM ITCS. KnowVault V2. Proprietary flagship demo.*