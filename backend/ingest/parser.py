"""
KnowVault V2 — Supreme Legal Advisor
====================================
ingest/parser.py — document parsing & ingestion primitives.

Multi-channel intake (the V2 secret sauce):
    upload  -> parse PDF/DOCX/TXT/MD from a client upload
    url     -> fetch + extract text from a public page (legislation, case DBs)
    webhook -> structured JSON payload (docs or URLs) pushed by the client
    inbox   -> (wiring-ready) watched mail folder

The parser is chunking + embedding + DB-persist agnostic; it returns clean
text and metadata that ingest.py turns into chunks+database rows.
"""
from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import httpx

from core.config import settings

log = logging.getLogger("knowvault.ingest")


@dataclass
class ParsedSource:
    """Clean text + metadata from any ingest channel."""
    title: str
    text: str
    mime_type: str
    source_type: str          # upload|url|webhook
    source_ref: str           # filename / URL / webhook event id
    source_url: str = ""      # clickable link (legal citation surface)
    doc_type: str = "generic" # generic|constitution|case_law|statute


# ---------------------------------------------------------------------------
# PDF text extraction (pure-python fallback; pypdf if available)
# ---------------------------------------------------------------------------
def _extract_pdf(data: bytes) -> str:
    try:
        from pypdf import PdfReader  # fast, pure python
        reader = PdfReader(io.BytesIO(data))
        pages = []
        for page in reader.pages[:200]:
            t = page.extract_text() or ""
            if t:
                pages.append(t)
        return "\n".join(pages)
    except Exception as e:
        log.warning("pypdf failed (%s) — trying regex text-bits fallback", e)
        # crude fallback: strip PDF streams of common text
        return _crude_pdf_text(data)


def _crude_pdf_text(data: bytes) -> str:
    """Very lossy fallback (only usable if pypdf missing). Keeps ASCII runs."""
    try:
        raw = data.decode("latin-1", errors="ignore")
        bits = re.findall(r"\(([^()]{4,})\)", raw)
        return "\n".join(bits)
    except Exception:
        return ""


# ---------------------------------------------------------------------------
# Plain text / markdown
# ---------------------------------------------------------------------------
def _extract_txt(data: bytes) -> str:
    for enc in ("utf-8", "utf-16", "latin-1"):
        try:
            return data.decode(enc)
        except Exception:
            continue
    return data.decode("utf-8", errors="ignore")


def _extract_docx(data: bytes) -> str:
    """Extract paragraphs from a .docx via python-docx if present."""
    try:
        import docx  # python-docx
        doc = docx.Document(io.BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs if p.text)
    except Exception as e:
        log.warning("python-docx unavailable (%s) — fallback to txt", e)
        return _extract_txt(data)


def _extract_html(text: str) -> str:
    """Strip tags + collapse whitespace from fetched HTML."""
    text = re.sub(r"<script[\s\S]*?</script>", " ", text, flags=re.I)
    text = re.sub(r"<style[\s\S]*?</style>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# ---------------------------------------------------------------------------
# Dispatch by mime/extension
# ---------------------------------------------------------------------------
def _parser_for(mime: str, fname: str = "") -> object:
    name = fname.lower()
    if mime == "application/pdf" or name.endswith(".pdf"):
        return _extract_pdf
    if mime.startswith("text/") or ".txt" in name or name.endswith((".md", ".markdown")):
        return _extract_txt
    if (mime == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            or name.endswith(".docx")):
        return _extract_docx
    if mime == "text/html" or name.endswith((".html", ".htm")):
        return lambda d: _extract_html(_extract_txt(d))
    return _extract_txt  # safest default


# ---------------------------------------------------------------------------
# Entry points
# ---------------------------------------------------------------------------
def parse_bytes(data: bytes, mime: str, fname: str = "") -> str:
    """Parse raw file bytes -> clean text."""
    try:
        return _parser_for(mime, fname)(data)
    except Exception as e:
        log.error("parse failed for %s: %s", fname or mime, e)
        return ""


async def fetch_url_to_text(url: str, timeout_s: int = None) -> Tuple[str, str]:
    """GET a URL, return (clean_text, final_content_type).

    Respects robots-ish politeness via CRAWL_USER_AGENT + CRAWL_POLITENESS_S.
    Only follows http(s). Used by the URL crawler + webhook url intake.
    """
    timeout_s = timeout_s or settings.CRAWL_TIMEOUT_S
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError(f"refusing non-http URL: {url}")
    headers = {
        "User-Agent": settings.CRAWL_USER_AGENT,
        "Accept": "text/html,application/pdf;q=0.9,*/*;q=0.8",
    }
    async with httpx.AsyncClient(timeout=timeout_s, follow_redirects=True, headers=headers) as client:
        r = await client.get(url)
        r.raise_for_status()
        ctype = (r.headers.get("content-type") or "").split(";")[0].strip()
        if "pdf" in ctype:
            text = _extract_pdf(r.content)
        elif "html" in ctype:
            text = _extract_html(r.content.decode("utf-8", errors="ignore"))
        else:
            text = _extract_txt(r.content)
        return text, ctype


def guess_doc_type(title_or_ref: str) -> str:
    """Heuristic: is this constitution, case-law, statute, or generic?"""
    s = title_or_ref.lower()
    if "constitution" in s:
        return "constitution"
    if any(k in s for k in ("case", "v.", "vs", "judgment", "verdict", "scc", "air")):
        return "case_law"
    if any(k in s for k in ("act", "code", "ordinance", "rule", "§", "section")):
        return "statute"
    return "generic"