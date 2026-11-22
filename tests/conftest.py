"""tests/conftest.py — Direct test client and fixtures for KnowVault V3.
Follows the NexusBridge-V3 DirectClient pattern for deterministic, sub-second test execution.
"""
from __future__ import annotations

import json
from typing import Any, Dict, Optional
import pytest
from services.common.db import db
from services.api.app.routers import health, tenants, documents, chat, connectors, admin, auth
from services.common.models import QueryRequest, OperationalProfile


class DirectResponse:
    def __init__(self, status_code: int, data: Any):
        self.status_code = status_code
        self._data = data
        self.text = json.dumps(data) if isinstance(data, (dict, list)) else str(data)

    def json(self) -> Any:
        return self._data


class DirectClient:
    """Zero-overhead direct route dispatcher avoiding asyncio/anyio event loop locks in Python 3.14."""

    def get(self, path: str, params: Optional[Dict[str, Any]] = None) -> DirectResponse:
        params = params or {}
        if path in ("/healthz", "/health"):
            return DirectResponse(200, health.healthz())
        elif path in ("/readyz", "/ready"):
            return DirectResponse(200, health.readyz())
        elif path in ("/api/v1/tenants", "/api/v1/tenants/"):
            return DirectResponse(200, db.get_tenants())
        elif path.startswith("/api/v1/tenants/"):
            tenant_id = path.rstrip("/").split("/")[-1]
            t = db.get_tenant(tenant_id)
            return DirectResponse(200, t) if t else DirectResponse(404, {"detail": "Not found"})
        elif path.startswith("/api/v1/documents/"):
            tid = "supreme-legal"
            if "?" in path:
                q = path.split("?")[1]
                for p in q.split("&"):
                    if p.startswith("tenant_id="):
                        tid = p.split("=")[1]
            return DirectResponse(200, db.get_documents(tid))
        elif path.startswith("/api/v1/connectors"):
            return DirectResponse(200, connectors.get_connectors("acme-corp"))
        return DirectResponse(404, {"detail": "Route not found"})

    def post(self, path: str, json: Optional[Dict[str, Any]] = None) -> DirectResponse:
        data = json or {}
        if path == "/api/v1/chat/":
            req = QueryRequest(
                tenant_id=data.get("tenant_id", "supreme-legal"),
                user_id=data.get("user_id", "user-1"),
                user_teams=data.get("user_teams", ["general"]),
                message=data.get("message", ""),
                operational_profile=OperationalProfile(data["operational_profile"]) if data.get("operational_profile") else None
            )
            res = chat.chat_query(req)
            return DirectResponse(200, res.model_dump())
        elif path == "/api/v1/auth/login":
            return DirectResponse(200, auth.login(auth.LoginRequest(**data)))
        return DirectResponse(404, {"detail": "Route not found"})

    def patch(self, path: str, json: Optional[Dict[str, Any]] = None) -> DirectResponse:
        data = json or {}
        if path.startswith("/api/v1/tenants/"):
            tenant_id = path.split("/")[-1]
            req = tenants.TenantUpdateRequest(**data)
            updated = tenants.update_tenant(tenant_id, req)
            return DirectResponse(200, updated)
        return DirectResponse(404, {"detail": "Route not found"})


@pytest.fixture(scope="session")
def client():
    return DirectClient()


@pytest.fixture(autouse=True)
def reset_db():
    db._seed_golden_data()
    yield
