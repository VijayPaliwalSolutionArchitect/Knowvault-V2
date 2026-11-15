"""
KnowVault V2 — Supreme Legal Advisor
====================================
ingest/pipeline.py — turns a ParsedSource into indexed, citable knowledge.

Flow: source -> parse -> chunk -> write chunks -> embed each -> store vectors
Each step is idempotent where possible (re-ingest appends; duplicates by
(tenant, source_ref) are skipped), so the admin panel and webhooks can post
the same source repeatedly without corrupting the index.

Document status lifecycle: pending -> ingesting -> ingested | partial | failed
"""
from __future__ import annotations

import logging
import uuid
from typing import List, Optional

from core import db
from rag.engine import chunk_text, embed_texts, VectorIndex, sniff_legal_citation
from core.config import settings
from ingest.parser import ParsedSource, guess_doc_type

log = logging.getLogger("knowvault.ingest")


async def ingest_source(tenant_id: str, source: ParsedSource) -> dict:
    """
    Ingest (or skip) a parsed source into the tenant's knowledge base.

    Returns a small report: {status, document_id, chunks, skipped}.
    """
    # 1. Idempotency: skip only if (tenant, source_ref) was FULLY ingested.
    #    A doc stuck at 'ingesting' (e.g. an earlier process died mid-run) must
    #    be re-ingested, not skipped forever.
    existing = await db.fetchrow(
        "SELECT id FROM documents WHERE tenant_id=%s AND source_ref=%s AND status='ingested'",
        (tenant_id, source.source_ref),
    )
    if existing:
        return {"status": "skipped", "document_id": existing["id"], "chunks": 0, "reason": "already-ingested"}

    # remove any stale/partial row so this insert wins on re-run
    await db.execute(
        "DELETE FROM documents WHERE tenant_id=%s AND source_ref=%s",
        (tenant_id, source.source_ref),
    )

    text = (source.text or "").strip()
    if not text or len(text) < 40:
        log.warning("Empty-source ingest attempt for %s", source.source_ref)
        return {"status": "failed", "reason": "empty"}

    # 2. Derive doc_type (auto-detect legal class for V2)
    doc_type = source.doc_type if source.doc_type != "generic" else guess_doc_type(source.title)

    # 3. Insert document row (pending)
    doc_id = str(uuid.uuid4())
    await db.execute(
        """
        INSERT INTO documents
          (id, tenant_id, title, source_type, source_ref, doc_type, mime_type,
           size_bytes, status, source_url)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (tenant_id, source_ref) DO NOTHING
        """,
        (doc_id, tenant_id, source.title, source.source_type, source.source_ref,
         doc_type, source.mime_type, len(text.encode("utf-8")), "ingesting",
         source.source_url),
    )
    # Confirm insert won (idempotency race)
    row = await db.fetchrow(
        "SELECT id, source_ref FROM documents WHERE tenant_id=%s AND source_ref=%s",
        (tenant_id, source.source_ref),
    )
    if not row or row["id"] != doc_id:
        return {"status": "skipped", "reason": "concurrent-insert", "document_id": (row or {}).get("id")}
    doc_id = row["id"]

    # 4. Chunk
    chunks = chunk_text(text)
    if not chunks:
        await db.execute("UPDATE documents SET status='failed', error_msg='no chunks' WHERE id=%s", (doc_id,))
        return {"status": "failed", "reason": "no-chunks"}

    # 5. Embed all chunks up-front (batch)
    try:
        vectors = await embed_texts(chunks)
    except Exception as e:
        log.warning("embed batch failed (%s) — storing chunks without vectors", e)
        vectors = []

    # 6. Write chunk rows + vectors
    ix = VectorIndex()
    per_chunk_citations = [
        sniff_legal_citation(c) for c in chunks
    ]
    written = 0
    for i, (chunk_text_, vec) in enumerate(zip(chunks, vectors + [None] * (len(chunks) - len(vectors)))):
        cite, ctype = per_chunk_citations[i]
        chunk_id = str(uuid.uuid4())
        await db.execute(
            """
            INSERT INTO chunks
              (id, tenant_id, document_id, chunk_index, content,
               legal_citation, legal_type, source_title, source_url, embedding_ref)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (chunk_id, tenant_id, doc_id, i, chunk_text_,
             cite, ctype, source.title, source.source_url,
             None if vec is None else f"{doc_id}:{i}"),
        )
        if vec is not None:
            ix.add(chunk_id, vec)
        written += 1

    # 7. Mark ingested
    await db.execute(
        "UPDATE documents SET status='ingested', ingested_at=now() WHERE id=%s", (doc_id,)
    )
    log.info("Ingested %s ('%s', %d chunks)", doc_type, source.title, written)
    return {"status": "ingested", "document_id": doc_id, "chunks": written, "doc_type": doc_type}