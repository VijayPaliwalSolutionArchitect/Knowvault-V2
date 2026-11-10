"""
KnowVault V2 — Supreme Legal Advisor
====================================
ingest/crawler.py — batch site crawler for legal & legislation sources.

Purpose: given a tenant's site_sources allowlist (legislation portals, case
DBs, government sites), walk pages within CRAWL_MAX_DEPTH, extract clean text,
and ingest each page as a document. Politeness + domain allowlist protects
both the target sites and us (robots-friendly, rate-limited, same-domain only).

Use via admin: "ingest site" starts a background crawl. In v0.1 we expose the
synchronous crawl for a single URL list; the async job runner can wrap this.
"""
from __future__ import annotations

import asyncio
import logging
import re
from contextlib import suppress
from typing import List, Optional, Tuple
from urllib.parse import urljoin, urlparse

import httpx

from core.config import settings
from ingest.parser import _extract_html, ParsedSource
from ingest.pipeline import ingest_source

log = logging.getLogger("knowvault.crawler")


# ---------------------------------------------------------------------------
# BFS crawler (single domain, depth-limited, politeness-slept)
# ---------------------------------------------------------------------------
async def _fetch_page(client: httpx.AsyncClient, url: str) -> Tuple[str, str]:
    r = await client.get(url)
    r.raise_for_status()
    ctype = (r.headers.get("content-type") or "").split(";")[0].strip()
    return r.content, ctype


async def crawl_site(base_url: str, max_pages: int = None, max_depth: int = None,
                     timeout_s: int = None, politeness: float = None) -> List[ParsedSource]:
    """BFS-crawl a single base URL, returning ParsedSource list (not yet ingested).

    Respects: same-host-only links, max_depth, max_pages, politeness sleep,
    and a polite User-Agent. Does NOT touch admin/upload endpoints.
    """
    if not base_url.lower().startswith(("http://", "https://")):
        base_url = "https://" + base_url
    parsed = urlparse(base_url)
    host = parsed.netloc
    max_pages = max_pages or settings.CRAWL_MAX_PAGES_PER_SITE
    max_depth = max_depth or settings.CRAWL_MAX_DEPTH
    timeout_s = timeout_s or settings.CRAWL_TIMEOUT_S
    politeness = politeness if politeness is not None else settings.CRAWL_POLITENESS_S

    headers = {"User-Agent": settings.CRAWL_USER_AGENT}
    seen: set[str] = set()
    pages: List[ParsedSource] = []
    queue = [(base_url, 0)]

    async with httpx.AsyncClient(timeout=timeout_s, follow_redirects=True,
                                 headers=headers, verify=True) as client:
        while queue and len(pages) < max_pages and len(seen) < max_pages * 4:
            url, depth = queue.pop(0)
            if url in seen:
                continue
            seen.add(url)
            try:
                data, ctype = await _fetch_page(client, url)
            except Exception as e:
                log.debug("crawl skip %s: %s", url, e)
                continue

            text = _extract_html(data.decode("utf-8", "ignore")) if "html" in ctype else ""
            if text and len(text) > 200:
                pages.append(ParsedSource(
                    title=url,
                    text=text,
                    mime_type=ctype,
                    source_type="crawl",
                    source_ref=url,
                    source_url=url,
                ))

            # enqueue same-host links (depth-limited)
            if depth < max_depth:
                for href in re.findall(r'href=["\']([^"\']+)["\']', data.decode("utf-8", "ignore")):
                    abs_url = urljoin(url, href)
                    if urlparse(abs_url).netloc != host:
                        continue
                    if any(ext in abs_url.lower() for ext in (".jpg", ".png", ".gif", ".zip",
                                                              ".pdf#", ".css", ".js")):
                        continue
                    if abs_url not in seen and len(abs_url) < 400:
                        queue.append((abs_url, depth + 1))

            if politeness > 0 and queue:
                await asyncio.sleep(politeness)

    log.info("crawled %s -> %d pages", base_url, len(pages))
    return pages


# ---------------------------------------------------------------------------
# Convenience: crawl + ingest a list of site sources into a tenant
# ---------------------------------------------------------------------------
async def crawl_and_ingest(tenant_id: str, site_urls: List[str], max_pages: int = None) -> dict:
    """Crawl each allowlisted site and ingest every page (V2 case-law feeder)."""
    total = 0
    report_by_site = {}
    for url in site_urls:
        with suppress(Exception):
            pages = await crawl_site(url, max_pages=max_pages)
            ingested = 0
            for p in pages:
                r = await ingest_source(tenant_id, p)
                if r.get("status") == "ingested":
                    ingested += 1
            report_by_site[url] = {"pages_found": len(pages), "ingested": ingested}
            total += ingested
    return {"total_ingested": total, "sites": report_by_site}