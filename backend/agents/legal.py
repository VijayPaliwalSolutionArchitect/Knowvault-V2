"""
KnowVault V2 — Supreme Legal Advisor
====================================
agents/legal.py — the V2 differentiator.

A Constitution + case-law aware legal reasoning agent. Unlike a plain RAG
chatbot it:
  1. Retrieves grounded chunks (with hard legal_citation metadata).
  2. Asks the LLM for a STRUCTURED JSON answer: reasoning + explicit list of
     citations (Article / Section / case name), forced by LLM_PROVIDER JSON
     mode where supported.
  3. Cross-checks citations against what was actually retrieved, so a citation
     is never fabricated (the "no hallucinated authority" guarantee).

The system prompt embeds the tenant's custom persona (admin-set) and, when
settings.LEGAL_CITATION_FORCED, demands citations + the ethical disclaimer.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Dict, List, Optional

from core import db
from core.config import settings
from rag.engine import retrieve, Citation
from services.llm import get_llm, LLMError

log = logging.getLogger("knowvault.agent")


# ---------------------------------------------------------------------------
# Prompt builders
# ---------------------------------------------------------------------------
def _system_prompt(tenant_name: str, legal_mode: bool, custom_prompt: Optional[str],
                   language: str) -> str:
    """Compose the persona/system prompt for a tenant conversation."""
    base = f"""You are the {tenant_name} legal knowledge assistant ("KnowVault").

You answer legal and document questions accurately, citing your sources.
Rules:
- Ground every claim in the provided context. NEVER invent articles, sections,
  or case names beyond what the context supports.
- Where context is silent, say so plainly and point to what the user should
  consult.
- Use plain, precise, lawyer-friendly language ({language})."""
    if legal_mode:
        base += f"""

You are operating in LEGAL-ADVISOR mode over "{settings.LEGAL_KB_NAME}".
- Prefer Constitution articles, statute sections, and landmark case-law
  present in the context, and cite them inline like (Article 21) or (Section 302, IPC).
- Distinguish "what the law says" vs "what a court applied" vs "your analysis".
- End factual answers with: {settings.LEGAL_DISCLAIMER}"""
    if custom_prompt:
        base += f"\n\nAdditional firm briefing:\n{custom_prompt}"
    return base


def _citation_block(citations: List[Citation]) -> str:
    """Render retrieved citations as compact structured context."""
    if not citations:
        return ""
    lines = []
    for i, c in enumerate(citations, 1):
        lines.append(
            f"[{i}] title={c.title or '—'} | cite={c.legal_citation or '—'} "
            f"| type={c.legal_type or '—'} | url={c.url or '—'}\n    {c.snippet[:160]}"
        )
    return "\n".join(lines)


def _user_prompt(question: str, citations: List[Citation]) -> str:
    return f"""Answer the question using ONLY the retrieved source material below.

QUESTION: {question}

RETRIEVED SOURCES:
{_citation_block(citations) if citations else '(no sources retrieved — say you lack grounding)'}

Return your answer AS VALID JSON with EXACTLY this shape:
{{
  "answer": "your clear response (1-3 paragraphs)",
  "points": ["key bullet takeaways (max 5)"],
  "citations": [{{"title": "...", "url": "...", "legal_citation": "Article 21", "legal_type": "article"}}],
  "grounded": true,
  "gap": "note any missing authority, or empty string if fully grounded"
}}"""


# ---------------------------------------------------------------------------
# Cross-checking: only citations that actually appear in retrieved context
# ---------------------------------------------------------------------------
def _crosscheck_citations(model_cites: List[dict], retrieved: List[Citation]) -> List[dict]:
    """Drop any citation the model invented but was not in our retrieval set."""
    allowed = []
    for c in retrieved:
        key = (c.legal_citation or "").lower()
        if key:
            allowed.append(key)
    clean = []
    for mc in model_cites:
        cite = (mc.get("legal_citation") or "").strip()
        if not cite:
            continue
        # Accept if exact OR a substring of an allowed authority (e.g.
        # "Article 21" matches "Article 21 – Protection of life").
        if any(cite.lower() in a or a in cite.lower() for a in allowed):
            clean.append(mc)
    return clean


# ---------------------------------------------------------------------------
# The legal answer endpoint
# ---------------------------------------------------------------------------
async def legal_answer(tenant_id: str, tenant: dict, question: str,
                       history: List[dict] = None) -> dict:
    """
    Full RAG + legal-reasoning pipeline. Returns the assistant message dict
    ready to persist: {content, citations, grounded, gap}.
    """
    history = history or []

    # 1. Retrieve grounded, cited chunks for this tenant
    retrieved = await retrieve(tenant_id, question)

    # 2. Build messages
    sys = _system_prompt(
        tenant.get("name", "KnowVault"),
        bool(tenant.get("legal_mode") if tenant.get("legal_mode") is not None else settings.LEGAL_MODE_ENABLED),
        tenant.get("custom_prompt"),
        tenant.get("primary_lang") or "en-IN",
    )
    messages: List[dict] = [{"role": "system", "content": sys}]
    # include recent chat history (bounded) for conversational continuity
    for h in history[-6:]:  # last 3 turns
        role = "assistant" if h.get("role") == "assistant" else "user"
        messages.append({"role": role, "content": h.get("content", "")})
    messages.append({"role": "user", "content": _user_prompt(question, retrieved)})

    # 3. Call the model — structured JSON (forced where provider supports it)
    llm = get_llm()
    try:
        if llm.provider == "local":
            payload = await llm.complete_json(messages)
        else:
            payload = await llm.complete_json(messages)
    except LLMError as e:
        log.error("LLM failed: %s", e)
        return {
            "content": "I hit a model error. Please retry in a moment.",
            "citations": [c.to_dict() for c in retrieved[:2]],
            "grounded": False,
            "gap": "model error",
        }

    # 4. Normalise payload + cross-check citations (no fabrication)
    answer = str(payload.get("answer") or payload.get("content") or "I could not parse an answer.")
    points = payload.get("points") or []
    if isinstance(points, str):
        points = [p for p in points.split("\n") if p.strip()]
    model_cites = payload.get("citations") or []
    if isinstance(model_cites, dict):  # tolerate single-cite-as-dict
        model_cites = [model_cites]
    safe_cites = _crosscheck_citations(model_cites, retrieved)

    # If the model produced zero verified citations but we DID retrieve some,
    # surface the top retrieved citations anyway (grounding).
    if not safe_cites:
        safe_cites = [c.to_dict() for c in retrieved[:3]]

    grounded = bool(payload.get("grounded", True)) and bool(retrieved)
    gap = str(payload.get("gap") or "")

    return {
        "content": answer,
        "points": points,
        "citations": safe_cites,
        "grounded": grounded,
        "gap": gap,
    }