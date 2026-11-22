"""tests/test_citation_grounding.py — Clickable citation provenance verification."""
from services.common.models import OperationalProfile
from services.rag.hybrid_engine import get_rag_engine


def test_legal_citations_contain_article_anchors():
    rag = get_rag_engine()
    res = rag.retrieve(
        query="What is Article 21 procedure established by law?",
        tenant_id="supreme-legal",
        user_teams=["legal", "general"],
        operational_profile=OperationalProfile.LEGAL
    )
    assert not res.refused
    assert len(res.citations) >= 1

    top_cit = res.citations[0]
    assert "Article 21" in top_cit.section_reference
    assert top_cit.page_number is not None
    assert top_cit.verified is True
    assert "personal liberty" in top_cit.snippet.lower()


def test_enterprise_citations_contain_section_anchors():
    rag = get_rag_engine()
    res = rag.retrieve(
        query="What is the daily meal per diem for travel reimbursement?",
        tenant_id="acme-corp",
        user_teams=["hr", "general"],
        operational_profile=OperationalProfile.ENTERPRISE
    )
    assert not res.refused
    assert len(res.citations) >= 1

    top_cit = res.citations[0]
    assert "Section 4.2" in top_cit.section_reference
    assert "$75" in top_cit.snippet
