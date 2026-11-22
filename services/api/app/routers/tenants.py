"""services/api/app/routers/tenants.py — Multi-tenant management and Operational Profile switcher."""
import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict
from typing import Any, Optional, Union
from services.common.db import db
from services.common.models import OperationalProfile

router = APIRouter()


class TenantCreateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    id: Optional[str] = None
    slug: Optional[str] = None
    display_name: Optional[str] = None
    brand_color: Optional[str] = "#2563eb"
    operational_profile: Optional[Union[OperationalProfile, str]] = None
    legal_mode: Optional[bool] = None
    llm_provider: Optional[str] = "local"
    llm_model: Optional[str] = "qwen2.5:latest"
    citation_forced: Optional[bool] = True
    voice_enabled: Optional[bool] = True
    site_sources: Optional[Any] = ""
    primary_lang: Optional[str] = "en"
    monthly_budget_usd: Optional[float] = 100.0
    hard_cap_usd: Optional[float] = 150.0


class TenantUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: Optional[str] = None
    display_name: Optional[str] = None
    slug: Optional[str] = None
    brand_color: Optional[str] = None
    operational_profile: Optional[Union[OperationalProfile, str]] = None
    legal_mode: Optional[bool] = None
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None
    citation_forced: Optional[bool] = None
    voice_enabled: Optional[bool] = None
    site_sources: Optional[Any] = None
    primary_lang: Optional[str] = None
    monthly_budget_usd: Optional[float] = None
    hard_cap_usd: Optional[float] = None


@router.get("/")
def list_tenants():
    return db.get_tenants()


@router.post("/")
def create_tenant(req: TenantCreateRequest):
    tenant_id = req.id or req.slug or req.name.lower().replace(" ", "-")
    profile = "legal" if req.legal_mode else "enterprise"
    if req.operational_profile:
        profile = req.operational_profile.value if hasattr(req.operational_profile, "value") else str(req.operational_profile)

    sources = req.site_sources
    if isinstance(sources, list):
        sources = ", ".join(sources)

    cur = db._conn.cursor()
    cur.execute("""
    INSERT INTO tenants (
        id, name, display_name, slug, brand_color, operational_profile,
        llm_provider, llm_model, legal_mode, citation_forced, voice_enabled,
        site_sources, primary_lang, monthly_budget_usd, hard_cap_usd
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        tenant_id, req.name, req.display_name or req.name, req.slug or tenant_id,
        req.brand_color or "#2563eb", profile,
        req.llm_provider or "local", req.llm_model or "qwen2.5:latest",
        1 if (req.legal_mode or profile == "legal") else 0,
        1 if req.citation_forced else 0,
        1 if req.voice_enabled else 0,
        sources or "", req.primary_lang or "en",
        req.monthly_budget_usd or 100.0, req.hard_cap_usd or 150.0
    ))
    db._conn.commit()
    return db.get_tenant(tenant_id)


@router.get("/{tenant_id}")
def get_tenant(tenant_id: str):
    t = db.get_tenant(tenant_id)
    if not t:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return t


@router.patch("/{tenant_id}")
def update_tenant(tenant_id: str, req: TenantUpdateRequest):
    t = db.get_tenant(tenant_id)
    if not t:
        raise HTTPException(status_code=404, detail="Tenant not found")

    cur = db._conn.cursor()
    if req.name is not None:
        cur.execute("UPDATE tenants SET name = ? WHERE id = ?", (req.name, tenant_id))
    if req.display_name is not None:
        cur.execute("UPDATE tenants SET display_name = ? WHERE id = ?", (req.display_name, tenant_id))
    if req.slug is not None:
        cur.execute("UPDATE tenants SET slug = ? WHERE id = ?", (req.slug, tenant_id))
    if req.operational_profile is not None:
        val = req.operational_profile.value if hasattr(req.operational_profile, "value") else str(req.operational_profile)
        cur.execute("UPDATE tenants SET operational_profile = ? WHERE id = ?", (val, tenant_id))
    if req.legal_mode is not None:
        cur.execute("UPDATE tenants SET legal_mode = ? WHERE id = ?", (1 if req.legal_mode else 0, tenant_id))
        cur.execute("UPDATE tenants SET operational_profile = ? WHERE id = ?", ("legal" if req.legal_mode else "enterprise", tenant_id))
    if req.brand_color is not None:
        cur.execute("UPDATE tenants SET brand_color = ? WHERE id = ?", (req.brand_color, tenant_id))
    if req.llm_provider is not None:
        cur.execute("UPDATE tenants SET llm_provider = ? WHERE id = ?", (req.llm_provider, tenant_id))
    if req.llm_model is not None:
        cur.execute("UPDATE tenants SET llm_model = ? WHERE id = ?", (req.llm_model, tenant_id))
    if req.citation_forced is not None:
        cur.execute("UPDATE tenants SET citation_forced = ? WHERE id = ?", (1 if req.citation_forced else 0, tenant_id))
    if req.voice_enabled is not None:
        cur.execute("UPDATE tenants SET voice_enabled = ? WHERE id = ?", (1 if req.voice_enabled else 0, tenant_id))
    if req.site_sources is not None:
        sources = req.site_sources
        if isinstance(sources, list):
            sources = ", ".join(sources)
        cur.execute("UPDATE tenants SET site_sources = ? WHERE id = ?", (sources, tenant_id))
    if req.primary_lang is not None:
        cur.execute("UPDATE tenants SET primary_lang = ? WHERE id = ?", (req.primary_lang, tenant_id))
    if req.monthly_budget_usd is not None:
        cur.execute("UPDATE tenants SET monthly_budget_usd = ? WHERE id = ?", (req.monthly_budget_usd, tenant_id))
    if req.hard_cap_usd is not None:
        cur.execute("UPDATE tenants SET hard_cap_usd = ? WHERE id = ?", (req.hard_cap_usd, tenant_id))
    db._conn.commit()

    return db.get_tenant(tenant_id)
