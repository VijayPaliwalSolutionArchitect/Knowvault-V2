"""
KnowVault V2 — Supreme Legal Advisor
====================================
api/admin.py — the superadmin control plane.

Everything an operator needs to run the white-label portal:
  - dashboard stats
  - tenant CRUD (create white-label clients, toggle legal mode, branding)
  - per-tenant document management (list, upload, ingest-by-URL)
  - webhook setup + recent events
  - read .env-driven settings (for the admin panel "Settings" page)

Every route requires a valid superadmin JWT (see Depends(get_superadmin)).
"""
from __future__ import annotations

import logging
import secrets
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from core import db
from core.config import settings
from core.security import decode_token
from ingest.parser import parse_bytes, fetch_url_to_text, ParsedSource
from ingest.pipeline import ingest_source

log = logging.getLogger("knowvault.admin")
router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


# ---------------------------------------------------------------------------
# Auth dependency
# ---------------------------------------------------------------------------
async def get_superadmin(authorization: Optional[str] = None):
    """FastAPI dependency resolving the Authorization header to a superadmin."""
    from fastapi import Header
    auth = None
    if authorization:
        auth = authorization
    if not auth:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if not auth.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    token = auth.split(" ", 1)[1]
    payload = decode_token(token)
    if not payload or payload.get("role") != "superadmin":
        raise HTTPException(status_code=403, detail="Superadmin required")
    return payload


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class TenantCreate(BaseModel):
    name: str
    slug: str
    description: str = ""
    brand_color: str = "#7c3aed"
    logo_url: str = ""
    primary_lang: str = "en-IN"
    llm_provider: str = "local"
    llm_model: str = "qwen2.5:latest"
    legal_mode: bool = True
    citation_forced: bool = True
    voice_enabled: bool = True
    voice_engine: str = "web"
    custom_prompt: str = ""
    site_sources: list = []


class TenantPatch(BaseModel):
    name: Optional[str] = None
    brand_color: Optional[str] = None
    logo_url: Optional[str] = None
    description: Optional[str] = None
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None
    legal_mode: Optional[bool] = None
    citation_forced: Optional[bool] = None
    voice_enabled: Optional[bool] = None
    voice_engine: Optional[str] = None
    custom_prompt: Optional[str] = None


# ---------------------------------------------------------------------------
# Dashboard stats
# ---------------------------------------------------------------------------
@router.get("/stats", dependencies=[Depends(get_superadmin)])
async def stats():
    # async aggregation — run together
    import asyncio
    tenants_c, docs_c, chunks_c, conv_c = await asyncio.gather(
        db.fetchrow("SELECT COUNT(*)::int AS n FROM tenants"),
        db.fetchrow("SELECT COUNT(*)::int AS n FROM documents"),
        db.fetchrow("SELECT COUNT(*)::int AS n FROM chunks"),
        db.fetchrow("SELECT COUNT(*)::int AS n FROM conversations"),
    )
    usage = await db.fetchrow(
        "SELECT COUNT(*)::int AS n FROM usage_log"
    )
    return {
        "tenants": tenants_c["n"], "documents": docs_c["n"], "chunks": chunks_c["n"],
        "conversations": conv_c["n"], "usage_queries": usage["n"],
    }


# ---------------------------------------------------------------------------
# Tenants CRUD
# ---------------------------------------------------------------------------
@router.get("/tenants", dependencies=[Depends(get_superadmin)])
async def list_tenants():
    return await db.fetch(
        "SELECT id, slug, name, description, brand_color, legal_mode, citation_forced, "
        "voice_enabled, llm_provider, llm_model, is_active, created_at FROM tenants "
        "ORDER BY created_at"
    )


@router.post("/tenants", dependencies=[Depends(get_superadmin)])
async def create_tenant(body: TenantCreate):
    slug = body.slug.strip().lower().replace(" ", "-")
    exists = await db.fetchrow("SELECT slug FROM tenants WHERE slug=%s", (slug,))
    if exists:
        raise HTTPException(status_code=409, detail="Tenant slug already exists")
    import json
    tid = uuid.uuid4()
    webhook_secret = secrets.token_urlsafe(24)
    await db.execute(
        """
        INSERT INTO tenants (id, slug, name, description, brand_color, logo_url,
          primary_lang, llm_provider, llm_model, legal_mode, citation_forced,
          voice_enabled, voice_engine, custom_prompt, site_sources, webhook_secret)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        (tid, slug, body.name, body.description, body.brand_color, body.logo_url,
         body.primary_lang, body.llm_provider, body.llm_model, body.legal_mode,
         body.citation_forced, body.voice_enabled, body.voice_engine,
         body.custom_prompt, json.dumps(body.site_sources), webhook_secret),
    )
    fresh = await db.fetchrow("SELECT id, slug, name FROM tenants WHERE id=%s", (tid,))
    return {**fresh, "webhook_secret": webhook_secret}


@router.patch("/tenants/{tid}", dependencies=[Depends(get_superadmin)])
async def patch_tenant(tid: str, body: TenantPatch):
    updates, params = [], []
    for field_name, value in body.model_dump(exclude_none=True).items():
        if field_name in {"site_sources"}:
            continue
        updates.append(f"{field_name}=%s")
        params.append(value)
    if not updates:
        return {"status": "no-op"}
    updates.append("updated_at=now()")
    params.append(tid)
    await db.execute(
        f"UPDATE tenants SET {', '.join(updates)} WHERE id=%s", params
    )
    return {"status": "updated", "id": tid}


# ---------------------------------------------------------------------------
# Per-tenant documents
# ---------------------------------------------------------------------------
@router.get("/tenants/{tid}/documents", dependencies=[Depends(get_superadmin)])
async def list_documents(tid: str):
    rows = await db.fetch(
        "SELECT id, title, source_type, doc_type, status, ingested_at, "
        "size_bytes FROM documents WHERE tenant_id=%s ORDER BY created_at DESC LIMIT 200",
        (tid,),
    )
    return {"documents": rows}


@router.post("/tenants/{tid}/documents/upload", dependencies=[Depends(get_superadmin)])
async def upload_document(tid: str, file: UploadFile = File(...)):
    data = await file.read()
    text = parse_bytes(data, file.content_type or "", file.filename or "")
    source = ParsedSource(
        title=file.filename or "upload",
        text=text,
        mime_type=file.content_type or "application/octet-stream",
        source_type="upload",
        source_ref=file.filename or "upload",
    )
    report = await ingest_source(tid, source)
    return report


@router.post("/tenants/{tid}/documents/ingest-url", dependencies=[Depends(get_superadmin)])
async def ingest_url(tid: str, body: dict):
    url = (body.get("url") or "").strip()
    if not url:
        raise HTTPException(status_code=400, detail="url required")
    text, ctype = await fetch_url_to_text(url)
    source = ParsedSource(
        title=url,
        text=text,
        mime_type=ctype,
        source_type="url",
        source_ref=url,
        source_url=url,
    )
    report = await ingest_source(tid, source)
    return report


# ---------------------------------------------------------------------------
# Webhooks
# ---------------------------------------------------------------------------
@router.get("/tenants/{tid}/webhooks", dependencies=[Depends(get_superadmin)])
async def tenant_webhooks(tid: str):
    tenant = await db.fetchrow("SELECT slug, webhook_secret FROM tenants WHERE id=%s", (tid,))
    events = await db.fetch(
        "SELECT id, event_id, payload_type, status, payload, created_at "
        "FROM webhook_events WHERE tenant_id=%s ORDER BY created_at DESC LIMIT 30", (tid,)
    )
    return {
        "webhook_url": f"{_public_base()}/api/v1/webhooks/{tenant['slug']}" if tenant else None,
        "secret": tenant["webhook_secret"] if tenant else None,
        "events": events,
    }


def _public_base() -> str:
    return f"http://localhost:{settings.API_PORT}"


# ---------------------------------------------------------------------------
# Settings (env-driven read)
# ---------------------------------------------------------------------------
@router.get("/settings", dependencies=[Depends(get_superadmin)])
async def read_settings():
    return {
        "llm_provider": settings.LLM_PROVIDER,
        "llm_model": settings.LLM_MODEL,
        "ollama_base_url": settings.OLLAMA_BASE_URL,
        "ollama_embed_model": settings.OLLAMA_EMBED_MODEL,
        "voice_engine": settings.VOICE_ENGINE,
        "voice_enabled": settings.VOICE_ENABLED,
        "legal_mode_enabled": settings.LEGAL_MODE_ENABLED,
        "legal_kb_name": settings.LEGAL_KB_NAME,
        "legal_citation_forced": settings.LEGAL_CITATION_FORCED,
        "chunk_size": settings.CHUNK_SIZE,
        "top_k": settings.TOP_K,
        "app_env": settings.APP_ENV,
        "legal_site_sources": settings.LEGAL_SITE_SOURCES,
    }