"""
KnowVault V2 — Supreme Legal Advisor
====================================
app/main.py — FastAPI application entrypoint.

Boots the API, mounts CORS (white-label portals call from other origins),
registers the three API routers (auth / tenants / webhooks / admin), and
ensures the upload/index directories exist. Run with:

    uvicorn app.main:app --host 0.0.0.0 --port 8090  (from backend/)

or `python -m app.main` for a quick dev boot.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure core/config loads .env before anything else
from dotenv import load_dotenv

load_dotenv()

from core.config import settings, get_settings  # noqa: E402
from core import db as dbmod                          # noqa: E402
from api.auth import router as auth_router                 # noqa: E402
from api.tenants import router as tenants_router           # noqa: E402
from api.admin import router as admin_router               # noqa: E402
from api.webhooks import router as webhooks_router         # noqa: E402

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
log = logging.getLogger("knowvault")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ---- startup -------------------------------------------------------
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    Path(settings.INDEX_DIR).mkdir(parents=True, exist_ok=True)
    # DB pool is created lazily on first query; warm it now to fail fast.
    try:
        await dbmod._ensure_pool()
        log.info("KnowVault V2 started (env=%s, llm=%s/%s)",
                 settings.APP_ENV, settings.LLM_PROVIDER, settings.LLM_MODEL)
    except Exception as e:  # pragma: no cover
        log.warning("DB not reachable at startup (is PostgreSQL running?): %s", e)
    yield
    # ---- shutdown ------------------------------------------------------
    await dbmod.close_pool()


app = FastAPI(
    title="KnowVault V2 — Supreme Legal Advisor",
    description="White-label, multi-tenant AI document & Constitution/case-law "
                "advisor with VOICE + CHAT, hard citations, and fully-local "
                "model option. SHIVAM ITCS.",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS — white-label portals must call from their own origins.
# Preflight handled automatically; adjust origins per deployment.
origins = []
if settings.WEB_ORIGIN:
    origins.append(settings.WEB_ORIGIN)
origins += ["http://localhost:5173", "http://127.0.0.1:5173",
            "http://localhost:3000", "https://vault.shivamitcs.com"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- routers -------------------------------------------------------------
app.include_router(auth_router)
app.include_router(tenants_router)
app.include_router(webhooks_router)
app.include_router(admin_router)


@app.get("/")
async def root():
    return {
        "service": settings.APP_NAME,
        "version": "2.0.0",
        "legal_mode": settings.LEGAL_MODE_ENABLED,
        "llm": {"provider": settings.LLM_PROVIDER, "model": settings.LLM_MODEL},
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "ok", "env": settings.APP_ENV}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.API_PORT, reload=True)