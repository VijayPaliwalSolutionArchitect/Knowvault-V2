"""tests/test_connectors.py — Tests for enterprise connectors (OneDrive, GDrive, Confluence, S3)."""
from services.common.models import OperationalProfile
from services.connectors.manager import get_connector_manager
from services.rag.hybrid_engine import get_rag_engine


def test_connector_manager_configs():
    mgr = get_connector_manager()
    configs = mgr.get_configs("acme-corp")
    assert "onedrive" in configs
    assert "google_drive" in configs
    assert "confluence" in configs
    assert "s3_storage" in configs


def test_connector_connection_probes():
    mgr = get_connector_manager()
    t_onedrive = mgr.test_connector("acme-corp", "onedrive")
    assert t_onedrive["status"] == "connected"

    t_gdrive = mgr.test_connector("acme-corp", "google_drive")
    assert t_gdrive["status"] == "connected"

    t_confluence = mgr.test_connector("acme-corp", "confluence")
    assert t_confluence["status"] == "connected"

    t_s3 = mgr.test_connector("supreme-legal", "s3_storage")
    assert t_s3["status"] == "connected"


def test_connector_sync_and_rag_retrieval():
    mgr = get_connector_manager()
    # Sync SharePoint documents into acme-corp
    payloads = mgr.sync_connector("acme-corp", "onedrive")
    assert len(payloads) >= 1
    assert "SharePoint" in payloads[0].title

    # Query newly synced content via RAG
    rag = get_rag_engine()
    res = rag.retrieve(
        query="M365 accounts inactive session timeout",
        tenant_id="acme-corp",
        user_teams=["compliance", "general"],
        operational_profile=OperationalProfile.ENTERPRISE
    )
    assert not res.refused
    assert len(res.citations) >= 1
    assert any("SharePoint" in c.doc_title for c in res.citations)
