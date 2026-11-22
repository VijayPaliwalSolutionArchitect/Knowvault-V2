"""services/mcp/mcp_server.py — FastMCP Tool Server for KnowVault V3.
Exposes tools for knowledge retrieval, provenance verification, and citation lookup.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
from services.common.db import db
from services.rag.hybrid_engine import get_rag_engine

_logger = logging.getLogger("mcp")


class FastMCPServer:
    """Lightweight MCP server exposing tools for LLMs, agent runtimes, and desktop workflows."""

    def __init__(self, name: str = "KnowVaultMCP"):
        self.name = name

    def search_knowledge_base(
        self,
        query: str,
        tenant_id: str = "supreme-legal",
        operational_profile: str = "legal"
    ) -> Dict[str, Any]:
        engine = get_rag_engine()
        result = engine.retrieve(query, tenant_id=tenant_id, user_teams=["legal", "general"])
        return {
            "query": query,
            "refused": result.refused,
            "refusal_reason": result.refusal_reason,
            "top_score": result.top_score,
            "citations": [c.model_dump() for c in result.citations]
        }

    def get_document_provenance(self, doc_id: str, tenant_id: str) -> Dict[str, Any]:
        chunks = db.get_chunks(tenant_id)
        matched = [c for c in chunks if c["doc_id"] == doc_id]
        return {
            "doc_id": doc_id,
            "tenant_id": tenant_id,
            "chunks_count": len(matched),
            "sections": [c.get("section_reference") for c in matched]
        }

    def verify_citation(self, claim_text: str, citation_text: str) -> Dict[str, Any]:
        words_claim = set(claim_text.lower().split())
        words_cite = set(citation_text.lower().split())
        overlap = len(words_claim & words_cite)
        is_grounded = overlap >= 3
        return {
            "claim": claim_text,
            "citation": citation_text,
            "grounded": is_grounded,
            "confidence": 0.95 if is_grounded else 0.20
        }


mcp = FastMCPServer()
