"""
KnowVault V2 — Supreme Legal Advisor
====================================
api/tenants.py — the public product endpoint.

Routes:
  GET  /api/v1/tenants/public/{slug}           -> white-label branding JSON
  POST /api/v1/tenants/{slug}/chat             -> ask the legal advisor (chat or voice mode)
  GET  /api/v1/tenants/{slug}/conversations    -> past conversations for a browser session

The chat handler is the heart: retrieve -> legal answer -> persist message +
citations + usage metering. Anonymous web users get a lightweight session_key
so conversations persist per browser without login (ideal for a white-label
portal where the client's customers just ask questions).
"""
from __future__ import annotations

import logging
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from core import db
from core.config import settings
from agents.legal import legal_answer

log = logging.getLogger("knowvault.tenants")
router = APIRouter(prefix="/api/v1/tenants", tags=["tenants"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class ChatIn(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    mode: str = "chat"                        # chat | voice
    session_key: str = ""
    history: list = []                        # [{role, content}] (last few turns)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
async def _get_active_tenant(slug: str) -> dict:
    tenant = await db.fetchrow(
        "SELECT * FROM tenants WHERE slug=%s AND is_active=TRUE", (slug,)
    )
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found or inactive")
    return tenant


# ---------------------------------------------------------------------------
# Public branding (white-label)
# ---------------------------------------------------------------------------
@router.get("/public/{slug}")
async def public_tenant(slug: str):
    tenant = await _get_active_tenant(slug)
    return {
        "slug": tenant["slug"],
        "name": tenant["name"],
        "description": tenant["description"],
        "brand_color": tenant["brand_color"],
        "logo_url": tenant["logo_url"],
        "primary_lang": tenant["primary_lang"],
        "legal_mode": tenant["legal_mode"],
        "citation_forced": tenant["citation_forced"],
        "voice_enabled": tenant["voice_enabled"],
        "voice_engine": tenant["voice_engine"],
    }


# ---------------------------------------------------------------------------
# Conversations for a session
# ---------------------------------------------------------------------------
@router.get("/{slug}/conversations")
async def list_conversations(slug: str, session_key: str = ""):
    tenant = await _get_active_tenant(slug)
    if not session_key:
        return {"conversations": []}
    rows = await db.fetch(
        "SELECT id, title, mode, created_at FROM conversations "
        "WHERE tenant_id=%s AND session_key=%s ORDER BY updated_at DESC LIMIT 20",
        (tenant["id"], session_key),
    )
    return {"conversations": rows}


# ---------------------------------------------------------------------------
# CHAT — the core legal-advisor turn
# ---------------------------------------------------------------------------
@router.post("/{slug}/chat")
async def chat(slug: str, body: ChatIn):
    tenant = await _get_active_tenant(slug)
    t0 = time.time()

    # 1. Resolve / create the conversation
    session_key = body.session_key or f"anon-{uuid.uuid4()}"
    conv_id = None
    if body.history:
        conv_id = (await db.fetchrow(
            "SELECT id FROM conversations WHERE tenant_id=%s AND session_key=%s "
            "ORDER BY updated_at DESC LIMIT 1", (tenant["id"], session_key)
        ) or {}).get("id")

    # 2. Run the legal reasoning pipeline
    result = await legal_answer(tenant["id"], tenant, body.question, body.history)

    # 3. Persist conversation (only create when we have history or a first Q)
    if not conv_id:
        title = body.question[:60] + ("…" if len(body.question) > 60 else "")
        conv_id = uuid.uuid4()
        await db.execute(
            "INSERT INTO conversations (id, tenant_id, session_key, mode, title) "
            "VALUES (%s,%s,%s,%s,%s)", (conv_id, tenant["id"], session_key, body.mode, title),
        )
    else:
        await db.execute(
            "UPDATE conversations SET updated_at=now() WHERE id=%s", (conv_id,)
        )

    # 4. Persist messages (user + assistant)
    latency = int((time.time() - t0) * 1000)
    citations_json = result.get("citations") or []
    await db.execute(
        "INSERT INTO messages (id, conversation_id, tenant_id, role, content, citations, latency_ms) "
        "VALUES (%s,%s,%s,'user',%s,'[]',%s)", (uuid.uuid4(), conv_id, tenant["id"], body.question, latency),
    )
    msg_id = uuid.uuid4()
    await db.execute(
        "INSERT INTO messages (id, conversation_id, tenant_id, role, content, citations, latency_ms) "
        "VALUES (%s,%s,%s,'assistant',%s,%s,%s)",
        (msg_id, conv_id, tenant["id"], result["content"], citations_json, latency),
    )

    # 5. Usage metering (per-tenant pricing view)
    await db.execute(
        "INSERT INTO usage_log (tenant_id, conversation_id, kind) VALUES (%s,%s,'query')",
        (tenant["id"], conv_id),
    )

    # 6. Voice response link (pass the answer text; frontend does Web-Speech TTS
    #    so no server round-trip needed in v0.1. audio_href reserved.)
    return {
        "conversation_id": conv_id,
        "message_id": msg_id,
        "content": result["content"],
        "points": result.get("points", []),
        "citations": citations_json,
        "grounded": result.get("grounded", True),
        "gap": result.get("gap", ""),
        "disclaimer": settings.LEGAL_DISCLAIMER if tenant["legal_mode"] else "",
        "mode": body.mode,
        "latency_ms": latency,
        "session_key": session_key,
    }