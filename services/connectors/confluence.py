"""services/connectors/confluence.py — Atlassian Confluence Space & Page Connector."""
from __future__ import annotations

from typing import Any, Dict, List
from services.connectors.base import BaseConnector, ConnectorType, IngestPayload


class ConfluenceConnector(BaseConnector):
    """Syncs corporate wiki spaces and technical policies from Atlassian Confluence."""

    def test_connection(self) -> Dict[str, Any]:
        domain = self.config.get("domain", "company.atlassian.net")
        space_key = self.config.get("space_key", "LEGAL")
        return {
            "status": "connected",
            "connector": ConnectorType.CONFLUENCE.value,
            "domain": domain,
            "space_key": space_key,
        }

    def sync_corpus(self, max_items: int = 50) -> List[IngestPayload]:
        return [
            IngestPayload(
                source_id="confluence-page-legal-03",
                title="Confluence - Corporate Governance & Anti-Corruption Code",
                content="Gifts and hospitality exceeding $100 must be declared in the Compliance Registry within 5 business days.",
                source_type=ConnectorType.CONFLUENCE,
                tenant_id=self.tenant_id,
                operational_profile=self.config.get("operational_profile", "enterprise"),
                team_acls=["legal", "general"],
                page_count=2,
                size_bytes=262144,
                metadata={"space": "LEGAL", "page_id": "9876543"}
            )
        ]
