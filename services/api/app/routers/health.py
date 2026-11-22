"""services/api/app/routers/health.py — Health and readiness endpoints."""
from fastapi import APIRouter
from services.common.config import settings

router = APIRouter()


@router.get("/healthz")
@router.get("/health")
def healthz():
    return {
        "status": "healthy",
        "service": "knowvault-core-api",
        "version": "3.0.0",
        "simulate_mode": settings.SIMULATE,
    }


@router.get("/readyz")
@router.get("/ready")
def readyz():
    return {
        "status": "ready",
        "dependencies": {
            "database": True,
            "rag_engine": True,
            "ai_router": True,
            "guardrails": True
        }
    }
