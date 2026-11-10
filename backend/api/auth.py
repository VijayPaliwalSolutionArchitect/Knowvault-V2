"""
KnowVault V2 — Supreme Legal Advisor
====================================
api/auth.py — authentication routes.

POST /api/v1/auth/login   -> exchange email+password for a JWT + user profile
POST /api/v1/auth/bootstrap -> create the first superadmin (idempotent,
                               only when no superadmin exists yet)

Kept deliberately small. Tenancy-driven auth means almost every other route
reads the JWT sub (user id) to resolve their tenant.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from core import db
from core.security import create_token, hash_password, verify_password
from core.config import settings

log = logging.getLogger("knowvault.auth")
router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class LoginIn(BaseModel):
    email: str
    password: str


class BootstrapIn(BaseModel):
    email: str
    password: str
    full_name: str = "Super Admin"


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------
@router.post("/login")
async def login(body: LoginIn):
    # A tenant user is identified by email; the same email could theoretically
    # exist across tenants, so we return the first active match.
    user = await db.fetchrow(
        "SELECT u.*, t.slug AS tenant_slug, t.name AS tenant_name "
        "FROM users u JOIN tenants t ON t.id = u.tenant_id "
        "WHERE u.email = %s AND u.is_active = TRUE LIMIT 1",
        (body.email.strip().lower(),),
    )
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_token({"sub": user["id"], "role": user["role"], "tenant_id": user["tenant_id"]})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user["id"], "email": user["email"], "full_name": user["full_name"],
            "role": user["role"], "tenant_id": user["tenant_id"],
            "tenant_slug": user["tenant_slug"], "tenant_name": user["tenant_name"],
        },
    }


# ---------------------------------------------------------------------------
# Bootstrap first superadmin (genderless, idempotent)
# ---------------------------------------------------------------------------
@router.post("/bootstrap")
async def bootstrap(body: BootstrapIn):
    exists = await db.fetchrow("SELECT id FROM users WHERE role='superadmin' LIMIT 1")
    if exists:
        raise HTTPException(status_code=400, detail="Superadmin already exists")
    email = body.email.strip().lower()
    # superadmin has tenant_id NULL (platform-wide)
    await db.execute(
        "INSERT INTO users (email, password_hash, full_name, role, tenant_id) "
        "VALUES (%s, %s, %s, 'superadmin', NULL)",
        (email, hash_password(body.password), body.full_name),
    )
    uid = await db.fetchrow("SELECT id FROM users WHERE email=%s", (email,))
    token = create_token({"sub": uid["id"], "role": "superadmin", "tenant_id": None})
    return {"access_token": token, "user": {"id": uid["id"], "email": email,
            "full_name": body.full_name, "role": "superadmin", "tenant_id": None}}