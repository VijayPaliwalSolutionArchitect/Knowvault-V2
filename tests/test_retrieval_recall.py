"""tests/test_retrieval_recall.py — Hybrid BM25 + Dense RRF ranking tests."""
from services.common.models import OperationalProfile
from services.rag.hybrid_engine import get_rag_engine


def test_hybrid_retrieval_combines_dense_and_sparse():
    rag = get_rag_engine()
    res = rag.retrieve(
        query="Article 32 Dr Ambedkar remedies Supreme Court",
        tenant_id="supreme-legal",
        user_teams=["legal", "general"],
        operational_profile=OperationalProfile.LEGAL
    )
    assert not res.refused
    assert len(res.chunks) >= 1
    top = res.chunks[0]
    assert top.dense_score > 0.0
    assert top.bm25_score > 0.0
    assert top.rrf_score > 0.0
    assert "Article 32" in top.section_reference


def test_refusal_on_irrelevant_query():
    rag = get_rag_engine()
    res = rag.retrieve(
        query="Alien spacecraft quantum hyperdrive acceleration",
        tenant_id="supreme-legal",
        user_teams=["legal", "general"],
        operational_profile=OperationalProfile.LEGAL
    )
    assert res.refused is True
    assert len(res.citations) == 0
