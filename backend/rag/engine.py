"""
KnowVault V2 — Supreme Legal Advisor
====================================
rag/engine.py — the retrieval pipeline (the "R" in RAG).

Two-stage retrieval tuned for dense legal text:
  1. Embedding search (cosine) on chunk vectors, kept locally (numpy) so the
     entire stack can run FULLY LOCAL (no vector DB call) v0.1.
  2. Cheap lexical re-rank (TF query hits) to surface the top-N within
     the embedding candidates — legal precision boost.

Returns Citation objects the legal agent turns into hard source links.

Embeddings are stored as .npy vectors on disk under settings.INDEX_DIR,
keyed by chunk id, so the DB stays portable and the index survives restarts.
"""
from __future__ import annotations

import math
import re
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple

import httpx
import numpy as np

from core.config import settings
from core import db
from services.llm import get_llm

log = logging.getLogger("knowvault.rag")


# ---------------------------------------------------------------------------
# Simple tokenizer for chunking + lexical scoring
# ---------------------------------------------------------------------------
_WORD_RE = re.compile(r"[A-Za-z0-9']+")

def _tokens(text: str) -> List[str]:
    return _WORD_RE.findall(text.lower())


# ---------------------------------------------------------------------------
# Citation model
# ---------------------------------------------------------------------------
@dataclass
class Citation:
    """One verifiable source a legal answer is grounded on."""
    title: str = ""
    url: str = ""
    legal_citation: str = ""          # "Article 21" | "Section 302 IPC" | case name
    legal_type: str = ""              # article | section | case | ordinance
    snippet: str = ""

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "url": self.url,
            "legal_citation": self.legal_citation,
            "legal_type": self.legal_type,
            "snippet": self.snippet[:240],
        }


@dataclass
class RetrievedChunk:
    """A chunk + its computed relevance + citation."""
    chunk: dict
    score: float
    citation: Citation


# ---------------------------------------------------------------------------
# Local vector index (simple .npy store)
# ---------------------------------------------------------------------------
class VectorIndex:
    """
    Minimal local vector store. Embeddings saved to
    {INDEX_DIR}/vectors.npy, mapping chunk-id -> vector by row order, with a
    sidecar JSON for id order. Good enough for v0.1 (single-tenant scale
    thousands of docs); swap for Qdrant/pgvector when a tenant exceeds ~50k
    chunks (env: INDEX_DIR + providers).
    """

    def __init__(self):
        self.dir = Path(settings.INDEX_DIR)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.emb_file = self.dir / "vectors.npy"
        self.ids_file = self.dir / "ids.json"
        self._matrix: Optional[np.ndarray] = None
        self._chunk_ids: List[str] = []
        self._load()

    def _load(self):
        if self.emb_file.exists() and self.ids_file.exists():
            try:
                self._matrix = np.load(self.emb_file)
                import json
                self._chunk_ids = json.loads(self.ids_file.read_text())
            except Exception as e:  # pragma: no cover
                log.warning("Vector index load failed: %s", e)
                self._matrix = None
                self._chunk_ids = []

    def add(self, chunk_id: str, vector: List[float]):
        """Append one vector + persist incrementally."""
        self._matrix = np.vstack([self._matrix, np.array(vector)]) if self._matrix is not None \
            else np.array([vector])
        self._chunk_ids.append(chunk_id)
        self._persist()

    def _persist(self):
        np.save(self.emb_file, self._matrix)
        import json
        self.ids_file.write_text(json.dumps(self._chunk_ids))

    def search(self, vector: List[float], top_k: int) -> List[Tuple[int, float]]:
        """Cosine-similarity search. Returns [(chunk_row_ix, score)]."""
        if self._matrix is None or len(self._matrix) == 0:
            return []
        q = np.array(vector)
        q_norm = np.linalg.norm(q) or 1.0
        mat_norm = np.linalg.norm(self._matrix, axis=1)
        denom = mat_norm * q_norm
        denom[denom == 0] = 1e-9
        scores = (self._matrix @ q) / denom
        top = np.argsort(-scores)[:top_k]
        return [(int(i), float(scores[i])) for i in top]


# ---------------------------------------------------------------------------
# Embeddings wrapper
# ---------------------------------------------------------------------------
async def embed_texts(texts: List[str]) -> List[List[float]]:
    """Embed several texts. Falls back to plain local hashing if the embed
    provider errors (so ingestion never blocks on vector availability)."""
    llm = get_llm()
    try:
        if llm.provider == "local":
            # Ollama supports batch-ish single call per text; fine at doc scale.
            out = []
            async with httpx.AsyncClient(timeout=60) as client:
                for t in texts:
                    r = await client.post(
                        f"{settings.OLLAMA_BASE_URL}/api/embeddings",
                        json={"model": settings.OLLAMA_EMBED_MODEL, "prompt": t},
                    )
                    r.raise_for_status()
                    out.append(r.json()["embedding"])
            return out
        # Cloud provider path (v0.2): batch via provider embed API
        return [await llm.embed(t) for t in texts]
    except Exception as e:
        log.warning("Embedding failed, falling back to hashed vectors: %s", e)
        return [_hash_vector(t, settings.EMBED_DIM) for t in texts]


def _hash_vector(text: str, dim: int) -> List[float]:
    """Deterministic local fallback vector (32-bit hashes of tokens)."""
    v = np.zeros(dim, dtype=np.float64)
    for tok in _tokens(text)[:64]:
        h = abs(hash(tok)) % dim
        v[h] += 1.0
    norm = np.linalg.norm(v) or 1.0
    return (v / norm).tolist()


# ---------------------------------------------------------------------------
# Chunking — legal-aware
# ---------------------------------------------------------------------------
def chunk_text(text: str, size: int = None, overlap: int = None) -> List[str]:
    """Split text into overlapping character chunks on word boundaries.
    Legal text is dense; a conservative overlap keeps context anchors."""
    size = size or settings.CHUNK_SIZE
    overlap = overlap or settings.CHUNK_OVERLAP
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= size:
        return [text] if text else []
    chunks: List[str] = []
    i = 0
    while i < len(text):
        end = min(i + size, len(text))
        if end < len(text):
            # break at last space to avoid splitting words
            space = text.rfind(" ", i + size // 2, end)
            if space != -1:
                end = space
        chunk = text[i:end].strip()
        if chunk:
            chunks.append(chunk)
        i = end if end == len(text) else end - overlap
        if i < 0:
            i = 0
    return chunks


# ---------------------------------------------------------------------------
# Legal citation sniffing (V2)
# ---------------------------------------------------------------------------
_CITE_PATTERNS = [
    (r"\bArticle\s+(\d+[A-Z]?)(?:\s*(?:of\s+the\s+)?Constitution)?\b", "article", "Article {0}"),
    (r"\bSection\s+(\d+[A-Z]?)(?:\s+[A-Z][a-zA-Z ]+)?\b", "section", "Section {0}"),
    (r"\bPart\s+([IVX]+)\b", "part", "Part {0}"),
    (r"\b(Schedule\s+[IVX]+)\b", "schedule", "Schedule {0}"),
    (r"\b(?:S\.|Sec\.)\s*(\d+)\b", "section", "Section {0}"),
]

def sniff_legal_citation(chunk_text: str) -> Tuple[str, str]:
    """Return (legal_citation, legal_type) for a chunk, or ("", "")."""
    head = chunk_text[:120]
    for pattern, ltype, fmt in _CITE_PATTERNS:
        m = re.search(pattern, head)
        if m:
            cite = m.group(0).strip()
            return cite, ltype
    return "", ""


# ---------------------------------------------------------------------------
# Lexical re-rank (stage 2)
# ---------------------------------------------------------------------------
def _lexical_score(query_tokens: List[str], chunk: str) -> float:
    tokens = _tokens(chunk)
    if not tokens:
        return 0.0
    counts = {t: tokens.count(t) for t in query_tokens}
    overlap = sum(counts.values())
    # penalise very long chunks so short precise hits win
    return overlap / math.sqrt(len(tokens))


# ---------------------------------------------------------------------------
# Full retrieval
# ---------------------------------------------------------------------------
async def retrieve(tenant_id: str, query: str, top_k: int = None, num_candidates: int = 96) -> List[RetrievedChunk]:
    """Find the most relevant chunks for a query within a tenant.

    1. Embed the query (or hash-fallback).
    2. Vector search the tenant's... (we search the GLOBAL index then filter by
       tenant; clean for v0.1, upgrade to per-tenant indexes when >100k rows).
    3. Lexical re-rank candidates → final top_k with citations.
    """
    top_k = top_k or settings.TOP_K
    llm = get_llm()
    vector = None
    try:
        vector = (await embed_texts([query]))[0]
    except Exception as e:
        log.warning("embed query failed: %s", e)

    ix = VectorIndex()
    scored_rows: List[Tuple[int, float]] = []
    if vector is not None:
        scored_rows = ix.search(vector, num_candidates)
    else:
        # No embeddings available: purely lexical scan of the tenant's chunks
        rows = await db.fetch(
            "SELECT id FROM chunks WHERE tenant_id=%s", (tenant_id,)
        )
        scored_rows = [(i, 0.0) for i in range(len(rows))]

    # Map row index -> chunk id -> DB row
    results: List[RetrievedChunk] = []
    q_tokens = _tokens(query)
    for row_ix, vec_score in scored_rows:
        if row_ix >= len(ix._chunk_ids):
            continue
        chunk_id = ix._chunk_ids[row_ix]
        chunk = await db.fetchrow("SELECT * FROM chunks WHERE id=%s", (chunk_id,))
        if not chunk or chunk["tenant_id"] != tenant_id:
            continue
        lex = _lexical_score(q_tokens, chunk["content"]) if settings.SIMILARITY_FALLBACK else 0.0
        final = 0.6 * vec_score + 0.4 * min(lex, 1.0)
        cite, ctype = (chunk["legal_citation"] or "", chunk["legal_type"] or "")
        if not cite:
            cite, ctype = sniff_legal_citation(chunk["content"] or "")
        results.append(RetrievedChunk(
            chunk=chunk,
            score=final,
            citation=Citation(
                title=chunk["source_title"] or chunk.get("source_ref") or "Legal source",
                url=chunk.get("source_url") or "",
                legal_citation=cite,
                legal_type=ctype,
                snippet=(chunk["content"] or "")[:240],
            ),
        ))

    # dedupe by chunk id, sort by final score, cut to top_k
    seen = set()
    ranked = []
    for rc in sorted(results, key=lambda r: r.score, reverse=True):
        if rc.chunk["id"] in seen:
            continue
        seen.add(rc.chunk["id"])
        ranked.append(rc)
    return ranked[:top_k]