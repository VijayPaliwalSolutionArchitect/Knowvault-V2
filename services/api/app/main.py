"""services/api/app/main.py — Core FastAPI Application for KnowVault V3.
Mounts routers for Auth, Tenants, Documents, Chat, Connectors, Admin, and Health.
"""
from __future__ import annotations

import logging
import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from services.common.config import settings
from services.api.app.routers import admin, auth, chat, connectors, documents, export, health, tenants

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
_logger = logging.getLogger("api")

app = FastAPI(
    title="KnowVault Enterprise AI Knowledge Platform",
    description="Multi-tenant, secure RAG portals with dual Legal & Enterprise operational profiles, .NET edge gateway, and hard evals gate.",
    version="3.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(health.router, tags=["Health"])
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(tenants.router, prefix="/api/v1/tenants", tags=["Tenants"])
app.include_router(documents.router, prefix="/api/v1/documents", tags=["Documents"])
app.include_router(chat.router, prefix="/api/v1/chat", tags=["Chat & RAG"])
app.include_router(connectors.router, prefix="/api/v1/connectors", tags=["Enterprise Connectors"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["SHIVAM Admin Console"])
app.include_router(export.router, prefix="/api/v1/export", tags=["Compliance Export"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("services.api.app.main:app", host=settings.API_HOST, port=settings.API_PORT, reload=True)
