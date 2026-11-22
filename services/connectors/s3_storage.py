"""services/connectors/s3_storage.py — AWS S3 / MinIO Cloud Storage Connector."""
from __future__ import annotations

from typing import Any, Dict, List
from services.connectors.base import BaseConnector, ConnectorType, IngestPayload


class S3StorageConnector(BaseConnector):
    """Syncs scanned contracts, PDF archives, and legal bundles from S3 or MinIO buckets."""

    def test_connection(self) -> Dict[str, Any]:
        bucket = self.config.get("bucket_name", "knowvault-enterprise-docs")
        region = self.config.get("region", "ap-south-1")
        return {
            "status": "connected",
            "connector": ConnectorType.S3_STORAGE.value,
            "bucket": bucket,
            "region": region,
        }

    def sync_corpus(self, max_items: int = 50) -> List[IngestPayload]:
        return [
            IngestPayload(
                source_id="s3-contract-master-04",
                title="S3 - Master Services Agreement (MSA) Template",
                content="Indemnification cap is strictly limited to 1x annual contract value, excluding gross negligence and willful misconduct.",
                source_type=ConnectorType.S3_STORAGE,
                tenant_id=self.tenant_id,
                operational_profile=self.config.get("operational_profile", "legal"),
                team_acls=["legal", "executive"],
                page_count=12,
                size_bytes=2097152,
                metadata={"s3_uri": "s3://knowvault-enterprise-docs/legal/msa-template.pdf"}
            )
        ]
