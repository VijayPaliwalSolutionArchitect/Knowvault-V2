"""services/common/models.py — Data schemas and contracts for KnowVault V3.
Includes Multi-Tenant constructs, Operational Profile (legal vs enterprise), Citations, and Document models.
"""
from __future__ import annotations

import enum
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class OperationalProfile(str, enum.Enum):
    """Operational Profile determines persona, retrieval strategy, and citation format."""
    LEGAL = "legal"               # Constitution of India, statutes, landmark case law, exact Article/Section citations
    ENTERPRISE = "enterprise"     # Enterprise corporate policies, manuals, contracts, doc/page citations


class Role(str, enum.Enum):
    SUPERADMIN = "superadmin"
    ADMIN = "admin"
    KNOWLEDGE_MANAGER = "knowledge_manager"
    MEMBER = "member"
    VIEWER = "viewer"


class Citation(BaseModel):
    id: str
    doc_id: str
    doc_title: str
    source_type: str              # file, web, onedrive, gdrive, confluence, s3
    page_number: Optional[int] = None
    section_reference: Optional[str] = None  # e.g., "Article 21", "Section 4(2)"
    snippet: str
    score: float
    verified: bool = True


class QueryRequest(BaseModel):
    tenant_id: str = "supreme-legal"
    user_id: str = "user-1"
    user_role: Role = Role.MEMBER
    user_teams: List[str] = Field(default_factory=lambda: ["legal", "general"])
    message: str
    operational_profile: Optional[OperationalProfile] = None  # None = use tenant default
    scope: str = "all"            # "all", "legal", "hr", "engineering", or folder ID
    stream: bool = False


class QueryResponse(BaseModel):
    answer: str
    citations: List[Citation] = Field(default_factory=list)
    operational_profile: OperationalProfile
    refused: bool = False
    refusal_reason: Optional[str] = None
    model_used: str = "local/qwen2.5"
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    trace_id: str = ""
    claims_verified: bool = True


class DocumentIngestStatus(str, enum.Enum):
    QUEUED = "queued"
    PARSING = "parsing"
    CHUNKING = "chunking"
    INDEXING = "indexing"
    INDEXED = "indexed"
    FAILED = "failed"


class DocumentMetadata(BaseModel):
    id: str
    tenant_id: str
    title: str
    source_type: str              # "file", "web", "onedrive", "gdrive", "confluence", "s3"
    operational_profile: OperationalProfile
    status: DocumentIngestStatus = DocumentIngestStatus.QUEUED
    team_acls: List[str] = Field(default_factory=lambda: ["general"])
    chunk_count: int = 0
    file_size_bytes: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    indexed_at: Optional[datetime] = None
    error_message: Optional[str] = None


class Tenant(BaseModel):
    id: str
    name: str
    display_name: str
    brand_color: str = "#2563eb"
    logo_url: Optional[str] = None
    operational_profile: OperationalProfile = OperationalProfile.ENTERPRISE
    monthly_budget_usd: float = 100.0
    hard_cap_usd: float = 150.0
    current_spend_usd: float = 0.0
    enabled: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
