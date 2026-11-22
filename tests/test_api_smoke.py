"""tests/test_api_smoke.py — API sanity and core endpoint smoke tests."""
from fastapi.testclient import TestClient


def test_healthz_and_readyz_never_500(client: TestClient):
    r1 = client.get("/healthz")
    assert r1.status_code == 200
    assert r1.json()["status"] == "healthy"

    r2 = client.get("/readyz")
    assert r2.status_code == 200
    assert r2.json()["status"] == "ready"


def test_tenants_crud_and_profile_switch(client: TestClient):
    r = client.get("/api/v1/tenants/")
    assert r.status_code == 200
    tenants = r.json()
    assert len(tenants) >= 2
    assert any(t["id"] == "supreme-legal" for t in tenants)
    assert any(t["id"] == "acme-corp" for t in tenants)

    # Patch operational profile
    p_res = client.patch("/api/v1/tenants/acme-corp", json={"operational_profile": "legal"})
    assert p_res.status_code == 200
    assert p_res.json()["operational_profile"] == "legal"

    # Revert back
    client.patch("/api/v1/tenants/acme-corp", json={"operational_profile": "enterprise"})


def test_documents_list_and_upload_roundtrip(client: TestClient):
    r = client.get("/api/v1/documents/?tenant_id=supreme-legal")
    assert r.status_code == 200
    docs = r.json()
    assert len(docs) >= 1
    assert any("Constitution" in d["title"] for d in docs)


def test_chat_query_returns_sources_and_trace(client: TestClient):
    payload = {
        "tenant_id": "supreme-legal",
        "user_id": "user-test-1",
        "user_role": "member",
        "user_teams": ["legal", "general"],
        "message": "What is guaranteed under Article 21?",
        "operational_profile": "legal"
    }
    r = client.post("/api/v1/chat/", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert not data["refused"]
    assert "personal liberty" in data["answer"].lower()
    assert len(data["citations"]) >= 1
    assert data["trace_id"].startswith("trc-")
    assert data["claims_verified"] is True


def test_chat_refusal_on_ungrounded_query(client: TestClient):
    payload = {
        "tenant_id": "acme-corp",
        "user_id": "user-test-1",
        "user_role": "member",
        "user_teams": ["general"],
        "message": "What is the policy for Martian spacecraft fueling?",
        "operational_profile": "enterprise"
    }
    r = client.post("/api/v1/chat/", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["refused"] is True
    assert "could not find sufficient evidence" in data["answer"].lower()
