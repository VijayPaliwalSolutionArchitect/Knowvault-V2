"""services/connectors/base.py — Abstract interface for enterprise document ingestion connectors."""
from __future__ import annotations

import abc
import enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


class ConnectorType(str, enum.Enum):
    FILE_UPLOAD = "file_upload"
    WEB_CRAWL = "web_crawl"
    ONEDRIVE = "onedrive"
    GOOGLE_DRIVE = "google_drive"
    CONFLUENCE = "confluence"
    S3_STORAGE = "s3_storage"
    WEBHOOK = "webhook"


@dataclass
class IngestPayload:
    source_id: str
    title: str
    content: str
    source_type: ConnectorType
    tenant_id: str
    operational_profile: str = "enterprise"
    metadata: Dict[str, Any] = field(default_factory=dict)
    team_acls: List[str] = field(default_factory=lambda: ["general"])
    page_count: int = 1
    size_bytes: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)


class BaseConnector(abc.ABC):
    """Uniform connector interface for all enterprise repositories."""

    def __init__(self, tenant_id: str, config: Dict[str, Any]):
        self.tenant_id = tenant_id
        self.config = config
        self.enabled = config.get("enabled", True)

    @abc.abstractmethod
    def test_connection(self) -> Dict[str, Any]:
        """Validates credentials, API reachability, and permissions."""
        pass

    @abc.abstractmethod
    def sync_corpus(self, max_items: int = 50) -> List[IngestPayload]:
        """Pulls updated documents and transforms into IngestPayload instances."""
        pass
