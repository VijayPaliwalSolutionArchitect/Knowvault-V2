"""services/connectors — Enterprise document ingestion connectors for KnowVault V3.
Includes Microsoft OneDrive / SharePoint, Google Drive, Atlassian Confluence, AWS S3, Web Crawl, and File Uploads.
"""
from services.connectors.base import BaseConnector, IngestPayload, ConnectorType
from services.connectors.manager import get_connector_manager

__all__ = ["BaseConnector", "IngestPayload", "ConnectorType", "get_connector_manager"]
