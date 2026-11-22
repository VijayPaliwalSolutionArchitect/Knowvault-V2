"""services/api/app/routers/auth.py — Authentication and session management."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.common.security import create_access_token

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str
    tenant_id: str = "supreme-legal"


class UserProfile(BaseModel):
    id: str
    username: str
    email: str
    role: str
    tenant_id: str
    teams: list[str]


@router.post("/login")
def login(req: LoginRequest):
    # Simulated auth for testing and local dev
    token = create_access_token({
        "sub": req.username,
        "tenant_id": req.tenant_id,
        "role": "knowledge_manager" if "admin" in req.username.lower() else "member"
    })
    return {
        "access_token": token,
        "token_type": "bearer",
        "tenant_id": req.tenant_id,
        "username": req.username
    }


@router.get("/me")
def get_current_user():
    return UserProfile(
        id="usr-sim-01",
        username="vijay.paliwal",
        email="vijay@shivamitcs.com",
        role="knowledge_manager",
        tenant_id="supreme-legal",
        teams=["legal", "general", "executive"]
    )
