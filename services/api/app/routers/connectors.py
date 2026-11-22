"""services/api/app/routers/connectors.py — Enterprise Connectors Configuration & Sync."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Any, Dict
from services.connectors.manager import get_connector_manager

router = APIRouter()


class ConnectorConfigUpdate(BaseModel):
    connector_type: str      # onedrive | google_drive | confluence | s3_storage
    config: Dict[str, Any]


@router.get("/")
def get_connectors(tenant_id: str = "acme-corp"):
    manager = get_connector_manager()
    return manager.get_configs(tenant_id)


@router.post("/update")
def update_connector_config(req: ConnectorConfigUpdate, tenant_id: str = "acme-corp"):
    manager = get_connector_manager()
    manager.update_config(tenant_id, req.connector_type, req.config)
    return {"status": "updated", "connector_type": req.connector_type}


@router.post("/test/{connector_type}")
def test_connector(connector_type: str, tenant_id: str = "acme-corp"):
    manager = get_connector_manager()
    return manager.test_connector(tenant_id, connector_type)


@router.post("/sync/{connector_type}")
def sync_connector(connector_type: str, tenant_id: str = "acme-corp"):
    manager = get_connector_manager()
    payloads = manager.sync_connector(tenant_id, connector_type)
    return {
        "status": "synced",
        "connector_type": connector_type,
        "documents_ingested": len(payloads),
        "items": [p.title for p in payloads]
    }
