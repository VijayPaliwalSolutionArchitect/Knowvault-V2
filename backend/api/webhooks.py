"""
KnowVault V2 — Supreme Legal Advisor
====================================
api/webhooks.py — programmatic intake ("push case-law/docs into a tenant").

The webhook channel is how a client's own systems (or an automation like an
automated case-JSON feed) push new documents/URLs into a tenant's knowledge
base without logging into the admin panel.

POST /api/v1/webhooks/{slug}
  x-secret: <tenant webhook_secret>          (from admin panel)
  {"event_id": "...", "payload": {"type": "url|doc", "url": "https://...", "title": "..."}}

Supports two payload types:
  url  -> fetch the URL and ingest it (best for legislation/PDF/case pages)
  doc  -> raw text under payload.text  (best for JSON feeds of judgments)

Idempotent via webhook_events.event_id — replay-safe.
"""
from __future__ import annotations

import logging
import uuid

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

from core import db
from ingest.parser import ParsedSource, fetch_url_to_text, guess_doc_type
from ingest.pipeline import ingest_source

log = logging.getLogger("knowvault.webhooks")
router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])


class WebhookPayload(BaseModel):
    event_id: str = ""
    payload: dict = Field(default_factory=dict)


@router.post("/{slug}")
async def receive(slug: str, body: WebhookPayload, request: Request,
                  x_secret: str = Header(default="")):
    tenant = await db.fetchrow("SELECT id, webhook_secret FROM tenants WHERE slug=%s", (slug,))
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    if not x_secret or x_secret != tenant["webhook_secret"]:
        raise HTTPException(status_code=401, detail="Invalid or missing x-secret")

    event_id = body.event_id or str(uuid.uuid4())
    # Idempotency: skip if this event was already processed
    dup = await db.fetchrow(
        "SELECT id FROM webhook_events WHERE tenant_id=%s AND event_id=%s",
        (tenant["id"], event_id),
    )
    if dup:
        return {"status": "skipped", "reason": "duplicate-event"}

    # Record the event (received) first
    ev = uuid.uuid4()
    await db.execute(
        "INSERT INTO webhook_events (id, tenant_id, event_id, payload_type, status, payload) "
        "VALUES (%s,%s,%s,%s,'received',%s)",
        (ev, tenant["id"], event_id, body.payload.get("type", "url"), body.payload),
    )

    ptype = body.payload.get("type", "url")
    title = body.payload.get("title") or ""
    try:
        if ptype == "doc":
            text = str(body.payload.get("text") or "")
            source = ParsedSource(
                title=title or "webhook-doc",
                text=text,
                mime_type="text/plain",
                source_type="webhook",
                source_ref=event_id,
                doc_type=guess_doc_type(title),
            )
        else:  # url
            url = body.payload.get("url") or ""
            if not url:
                raise ValueError("url required for type=url")
            text, ctype = await fetch_url_to_text(url)
            source = ParsedSource(
                title=title or url,
                text=text,
                mime_type=ctype,
                source_type="webhook",
                source_ref=event_id,
                source_url=url,
                doc_type=guess_doc_type(title or url),
            )
        report = await ingest_source(tenant["id"], source)

        # Mark event processed
        await db.execute(
            "UPDATE webhook_events SET status='processed', processed_at=now() WHERE id=%s", (ev,)
        )
        return {"status": "processed", "report": report, "event_id": event_id}
    except Exception as e:
        await db.execute(
            "UPDATE webhook_events SET status='failed', processed_at=now(), error_msg=%s WHERE id=%s",
            (str(e)[:500], ev),
        )
        raise HTTPException(status_code=500, detail=f"ingest failed: {e}")