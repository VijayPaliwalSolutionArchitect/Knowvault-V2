"""services/connectors/onedrive_graph.py — Microsoft 365 OneDrive & SharePoint Graph API Connector."""
from __future__ import annotations

from typing import Any, Dict, List
from services.connectors.base import BaseConnector, ConnectorType, IngestPayload


class OneDriveGraphConnector(BaseConnector):
    """Syncs corporate policies and documents from Microsoft SharePoint / OneDrive via Graph API."""

    def test_connection(self) -> Dict[str, Any]:
        tenant_guid = self.config.get("tenant_guid", "mock-tenant-guid")
        client_id = self.config.get("client_id", "mock-client-id")
        return {
            "status": "connected",
            "connector": ConnectorType.ONEDRIVE.value,
            "target": f"Tenant {tenant_guid} / App {client_id}",
            "scopes": ["Files.Read.All", "Sites.Read.All"]
        }

    def sync_corpus(self, max_items: int = 50) -> List[IngestPayload]:
        # Simulated golden enterprise documents from SharePoint library
        return [
            IngestPayload(
                source_id="graph-sp-policy-01",
                title="SharePoint - Global Information Security Policy",
                content="Mandatory 2FA/MFA is enforced across all enterprise M365 accounts. Inactive sessions time out after 15 minutes.",
                source_type=ConnectorType.ONEDRIVE,
                tenant_id=self.tenant_id,
                operational_profile=self.config.get("operational_profile", "enterprise"),
                team_acls=["compliance", "general"],
                page_count=4,
                size_bytes=1048576,
                metadata={"site_url": "https://company.sharepoint.com/sites/compliance"}
            )
        ]
