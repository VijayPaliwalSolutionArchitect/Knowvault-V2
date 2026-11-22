"""services/connectors/manager.py — Connector Registry & Synchronization Manager."""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
from services.common.db import db
from services.connectors.base import BaseConnector, ConnectorType, IngestPayload
from services.connectors.onedrive_graph import OneDriveGraphConnector
from services.connectors.google_drive import GoogleDriveConnector
from services.connectors.confluence import ConfluenceConnector
from services.connectors.s3_storage import S3StorageConnector

_logger = logging.getLogger("connectors.manager")


class ConnectorManager:
    """Manages multi-tenant configuration, test probes, and synchronization for all enterprise connectors."""

    CONNECTOR_CLASSES = {
        ConnectorType.ONEDRIVE.value: OneDriveGraphConnector,
        ConnectorType.GOOGLE_DRIVE.value: GoogleDriveConnector,
        ConnectorType.CONFLUENCE.value: ConfluenceConnector,
        ConnectorType.S3_STORAGE.value: S3StorageConnector,
    }

    def __init__(self):
        # In-memory tenant connector configuration registry
        self._tenant_configs: Dict[str, Dict[str, Dict[str, Any]]] = {
            "supreme-legal": {
                ConnectorType.S3_STORAGE.value: {
                    "enabled": True, "bucket_name": "supreme-legal-vault", "region": "ap-south-1", "operational_profile": "legal"
                },
                ConnectorType.ONEDRIVE.value: {
                    "enabled": True, "tenant_guid": "legal-org-guid", "client_id": "app-id-99", "operational_profile": "legal"
                },
                ConnectorType.GOOGLE_DRIVE.value: {
                    "enabled": False, "service_account_email": "", "shared_drive_id": "", "operational_profile": "legal"
                },
                ConnectorType.CONFLUENCE.value: {
                    "enabled": False, "domain": "", "space_key": "", "operational_profile": "legal"
                }
            },
            "acme-corp": {
                ConnectorType.ONEDRIVE.value: {
                    "enabled": True, "tenant_guid": "acme-tenant-guid", "client_id": "acme-client-id", "operational_profile": "enterprise"
                },
                ConnectorType.GOOGLE_DRIVE.value: {
                    "enabled": True, "service_account_email": "bot@acme.iam.gserviceaccount.com", "shared_drive_id": "0B123456", "operational_profile": "enterprise"
                },
                ConnectorType.CONFLUENCE.value: {
                    "enabled": True, "domain": "acme.atlassian.net", "space_key": "CORP", "operational_profile": "enterprise"
                },
                ConnectorType.S3_STORAGE.value: {
                    "enabled": True, "bucket_name": "acme-corp-vault", "region": "us-east-1", "operational_profile": "enterprise"
                }
            }
        }

    def get_configs(self, tenant_id: str) -> Dict[str, Dict[str, Any]]:
        return self._tenant_configs.get(tenant_id, {
            c_type: {"enabled": False} for c_type in self.CONNECTOR_CLASSES
        })

    def update_config(self, tenant_id: str, connector_type: str, config: Dict[str, Any]):
        if tenant_id not in self._tenant_configs:
            self._tenant_configs[tenant_id] = {}
        self._tenant_configs[tenant_id][connector_type] = config

    def test_connector(self, tenant_id: str, connector_type: str) -> Dict[str, Any]:
        cls = self.CONNECTOR_CLASSES.get(connector_type)
        if not cls:
            return {"status": "error", "message": f"Unsupported connector: {connector_type}"}

        cfg = self.get_configs(tenant_id).get(connector_type, {})
        connector: BaseConnector = cls(tenant_id, cfg)
        return connector.test_connection()

    def sync_connector(self, tenant_id: str, connector_type: str) -> List[IngestPayload]:
        cls = self.CONNECTOR_CLASSES.get(connector_type)
        if not cls:
            return []

        cfg = self.get_configs(tenant_id).get(connector_type, {})
        connector: BaseConnector = cls(tenant_id, cfg)
        payloads = connector.sync_corpus()

        # Ingest payloads into database
        for p in payloads:
            doc_id = f"doc-{p.source_id}"
            db.add_document(
                doc_data={
                    "id": doc_id,
                    "tenant_id": tenant_id,
                    "title": p.title,
                    "source_type": p.source_type.value,
                    "operational_profile": p.operational_profile,
                    "status": "indexed",
                    "team_acls": p.team_acls,
                    "file_size_bytes": p.size_bytes
                },
                chunks=[{
                    "id": f"chunk-{p.source_id}-1",
                    "content": p.content,
                    "section_reference": p.title,
                    "page_number": 1,
                    "team_acls": p.team_acls,
                }]
            )
        return payloads


_manager = ConnectorManager()


def get_connector_manager() -> ConnectorManager:
    return _manager
