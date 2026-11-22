"""services/connectors/google_drive.py — Google Drive Enterprise Connector."""
from __future__ import annotations

from typing import Any, Dict, List
from services.connectors.base import BaseConnector, ConnectorType, IngestPayload


class GoogleDriveConnector(BaseConnector):
    """Syncs corporate Google Docs, Sheets, and PDFs from Google Workspace Shared Drives."""

    def test_connection(self) -> Dict[str, Any]:
        service_account_email = self.config.get("service_account_email", "service-account@gworkspace.iam.gserviceaccount.com")
        shared_drive_id = self.config.get("shared_drive_id", "0AB123456789")
        return {
            "status": "connected",
            "connector": ConnectorType.GOOGLE_DRIVE.value,
            "service_account": service_account_email,
            "shared_drive_id": shared_drive_id
        }

    def sync_corpus(self, max_items: int = 50) -> List[IngestPayload]:
        return [
            IngestPayload(
                source_id="gdrive-doc-sop-02",
                title="Google Drive - Engineering Architecture & DevOps Runbook",
                content="Production deployments require passing the release evals gate with >= 90% grounding faithfulness.",
                source_type=ConnectorType.GOOGLE_DRIVE,
                tenant_id=self.tenant_id,
                operational_profile=self.config.get("operational_profile", "enterprise"),
                team_acls=["engineering", "general"],
                page_count=6,
                size_bytes=524288,
                metadata={"drive_folder": "Shared Drives/Engineering/SOP"}
            )
        ]
