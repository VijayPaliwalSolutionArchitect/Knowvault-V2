"""services/common/config.py — 12-factor configuration for KnowVault V3.
Owner: SHIVAM ITCS · Enterprise configuration loaded from environment variables with sensible defaults.
"""
from __future__ import annotations

import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Environment & Simulation
    ENV: str = os.getenv("ENV", "development")
    SIMULATE: bool = os.getenv("SIMULATE", "1").lower() in ("1", "true", "yes")
    DEBUG: bool = os.getenv("DEBUG", "1").lower() in ("1", "true", "yes")

    # API & Gateway Ports
    API_PORT: int = int(os.getenv("PORT", os.getenv("API_PORT", "8090")))
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    GATEWAY_PORT: int = int(os.getenv("GATEWAY_PORT", "8085"))
    GATEWAY_INTERNAL_TOKEN: str = os.getenv("GATEWAY_INTERNAL_TOKEN", "knowvault_internal_gw_token_v3")

    # Security & Auth
    SECRET_KEY: str = os.getenv("SECRET_KEY", "knowvault-enterprise-secret-key-super-secure-32bytes")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    WEBHOOK_SECRET: str = os.getenv("WEBHOOK_SECRET", "knowvault_dev_secret_key_32_bytes")

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./knowvault.db")
    QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # RAG & Embeddings
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "bge-m3")
    RERANKER_MODEL: str = os.getenv("RERANKER_MODEL", "bge-reranker-v2-m3")
    DEFAULT_RETRIEVAL_TOP_K: int = 20
    DEFAULT_RERANK_TOP_N: int = 5
    REFUSAL_CONFIDENCE_THRESHOLD: float = float(os.getenv("REFUSAL_THRESHOLD", "0.35"))

    # Observability
    LANGFUSE_HOST: str = os.getenv("LANGFUSE_HOST", "http://localhost:3000")
    LANGFUSE_PUBLIC_KEY: str = os.getenv("LANGFUSE_PUBLIC_KEY", "pk-lf-simulated")
    LANGFUSE_SECRET_KEY: str = os.getenv("LANGFUSE_SECRET_KEY", "sk-lf-simulated")


settings = Settings()
