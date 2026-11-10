"""
KnowVault V2 — Supreme Legal Advisor
====================================
core/config.py — frozen, strongly-typed, 100% .env-driven configuration.

Every tunable lives in `.env` (see .env.example). This module parses and
freezes them once at import so the rest of the app reads plain attributes
(`settings.LLM_MODEL`) instead of re-reading os.environ everywhere.
"""
from __future__ import annotations

import os
from functools import lru_cache
from dataclasses import dataclass, field, fields
from typing import List, Optional

from pydantic import field_validator


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _env(key: str, default: str = "") -> str:
    """Read an env var, falling back to default. Trims stray quotes."""
    val = os.getenv(key, default)
    if isinstance(val, str):
        val = val.strip().strip('"').strip("'")
    return val


def _env_bool(key: str, default: bool = False) -> bool:
    raw = _env(key, "true" if default else "false").lower()
    return raw in {"1", "true", "yes", "on"}


def _env_int(key: str, default: int) -> int:
    try:
        return int(_env(key, str(default)))
    except (TypeError, ValueError):
        return default


def _env_list(key: str, default: str = "") -> List[str]:
    raw = _env(key, default)
    if not raw:
        return []
    return [item.strip() for item in raw.split(",") if item.strip()]


# ---------------------------------------------------------------------------
# The settings object
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Settings:
    """Immutable application settings, frozen once at startup.

    Providing default=False/None to every optional field lets us construct
    a Settings without a real .env during tests.
    """

    # --- application --------------------------------------------------
    APP_NAME: str = "KnowVault V2"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"
    API_PORT: int = 8090
    WEB_ORIGIN: str = "http://localhost:5173"

    # --- database -----------------------------------------------------
    DATABASE_URL: str = "postgresql://aurora@localhost:5544/knowvault"
    DB_POOL_MIN: int = 1
    DB_POOL_MAX: int = 10

    # --- LLM ----------------------------------------------------------
    LLM_PROVIDER: str = "local"
    LLM_MODEL: str = "qwen2.5:latest"
    LLM_TEMPERATURE: float = 0.2
    LLM_MAX_TOKENS: int = 1500
    LLM_TIMEOUT_S: int = 120
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_EMBED_MODEL: str = "qwen2.5:latest"

    # cloud keys (empty unless provider != local)
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    GOOGLE_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    LITELLM_BASE_URL: str = ""
    LITELLM_API_KEY: str = ""

    # --- embeddings / retrieval --------------------------------------
    EMBED_DIM: int = 3584
    CHUNK_SIZE: int = 900
    CHUNK_OVERLAP: int = 150
    TOP_K: int = 6
    RERANK_TOP_K: int = 4
    SIMILARITY_FALLBACK: bool = True

    # --- ingestion ----------------------------------------------------
    UPLOAD_DIR: str = "./data/uploads"
    INDEX_DIR: str = "./data/index"
    CRAWL_USER_AGENT: str = "KnowVaultBot/2.0 (+https://shivamitcs.com)"
    CRAWL_TIMEOUT_S: int = 30
    CRAWL_MAX_DEPTH: int = 1
    CRAWL_POLITENESS_S: float = 1.0
    CRAWL_MAX_PAGES_PER_SITE: int = 50
    LEGAL_SITE_SOURCES: List[str] = field(default_factory=list)

    # --- legal advisor (V2) ------------------------------------------
    LEGAL_MODE_ENABLED: bool = True
    LEGAL_KB_NAME: str = "Constitution of India + Select Case Law"
    LEGAL_CITATION_FORCED: bool = True
    LEGAL_DISCLAIMER: str = "*AI-assisted legal reference. Not a substitute for counsel.**"

    # --- voice --------------------------------------------------------
    VOICE_ENABLED: bool = True
    VOICE_ENGINE: str = "web"
    VOICE_INPUT_LANG: str = "en-IN"
    VOICE_RESPONSE_LANG: str = "en-IN"
    VOICE_RATE: float = 1.0
    VOICE_PITCH: float = 1.0

    # --- auth ----------------------------------------------------------
    SECRET_KEY: str = "change-me"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    ADMIN_FIRST_EMAIL: str = "vijay@shivamitcs.com"
    ADMIN_FIRST_PASSWORD: str = "change-me"
    JWT_ALGORITHM: str = "HS256"

    # --- observability -------------------------------------------------
    TRACING_ENABLED: bool = False
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_SECRET_KEY: str = ""
    LANGFUSE_HOST: str = "http://localhost:3000"

    @field_validator("LEGAL_SITE_SOURCES", mode="before")
    @classmethod
    def _split_sources(cls, v):
        if isinstance(v, str):
            return [x.strip() for x in v.split(",") if x.strip()]
        return v or []


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Build the frozen Settings once from real env (cached)."""
    return Settings(
        APP_NAME=_env("APP_NAME", "KnowVault V2"),
        APP_ENV=_env("APP_ENV", "development"),
        LOG_LEVEL=_env("LOG_LEVEL", "INFO"),
        API_PORT=_env_int("API_PORT", 8090),
        WEB_ORIGIN=_env("WEB_ORIGIN", "http://localhost:5173"),
        DATABASE_URL=_env("DATABASE_URL", "postgresql://aurora@localhost:5544/knowvault"),
        DB_POOL_MIN=_env_int("DB_POOL_MIN", 1),
        DB_POOL_MAX=_env_int("DB_POOL_MAX", 10),
        LLM_PROVIDER=_env("LLM_PROVIDER", "local"),
        LLM_MODEL=_env("LLM_MODEL", "qwen2.5:latest"),
        LLM_TEMPERATURE=float(_env("LLM_TEMPERATURE", "0.2") or 0.2),
        LLM_MAX_TOKENS=_env_int("LLM_MAX_TOKENS", 1500),
        LLM_TIMEOUT_S=_env_int("LLM_TIMEOUT_S", 120),
        OLLAMA_BASE_URL=_env("OLLAMA_BASE_URL", "http://localhost:11434"),
        OLLAMA_EMBED_MODEL=_env("OLLAMA_EMBED_MODEL", "qwen2.5:latest"),
        OPENAI_API_KEY=_env("OPENAI_API_KEY"),
        ANTHROPIC_API_KEY=_env("ANTHROPIC_API_KEY"),
        GOOGLE_API_KEY=_env("GOOGLE_API_KEY"),
        GROQ_API_KEY=_env("GROQ_API_KEY"),
        LITELLM_BASE_URL=_env("LITELLM_BASE_URL"),
        LITELLM_API_KEY=_env("LITELLM_API_KEY"),
        EMBED_DIM=_env_int("EMBED_DIM", 3584),
        CHUNK_SIZE=_env_int("CHUNK_SIZE", 900),
        CHUNK_OVERLAP=_env_int("CHUNK_OVERLAP", 150),
        TOP_K=_env_int("TOP_K", 6),
        RERANK_TOP_K=_env_int("RERANK_TOP_K", 4),
        SIMILARITY_FALLBACK=_env_bool("SIMILARITY_FALLBACK", True),
        UPLOAD_DIR=_env("UPLOAD_DIR", "./data/uploads"),
        INDEX_DIR=_env("INDEX_DIR", "./data/index"),
        CRAWL_USER_AGENT=_env("CRAWL_USER_AGENT", "KnowVaultBot/2.0"),
        CRAWL_TIMEOUT_S=_env_int("CRAWL_TIMEOUT_S", 30),
        CRAWL_MAX_DEPTH=_env_int("CRAWL_MAX_DEPTH", 1),
        CRAWL_POLITENESS_S=float(_env("CRAWL_POLITENESS_S", "1.0") or 1.0),
        CRAWL_MAX_PAGES_PER_SITE=_env_int("CRAWL_MAX_PAGES_PER_SITE", 50),
        LEGAL_SITE_SOURCES=_env_list("LEGAL_SITE_SOURCES"),
        LEGAL_MODE_ENABLED=_env_bool("LEGAL_MODE_ENABLED", True),
        LEGAL_KB_NAME=_env("LEGAL_KB_NAME", "Constitution of India + Select Case Law"),
        LEGAL_CITATION_FORCED=_env_bool("LEGAL_CITATION_FORCED", True),
        LEGAL_DISCLAIMER=_env("LEGAL_DISCLAIMER", "*AI-assisted legal reference. Not a substitute for counsel.**"),
        VOICE_ENABLED=_env_bool("VOICE_ENABLED", True),
        VOICE_ENGINE=_env("VOICE_ENGINE", "web"),
        VOICE_INPUT_LANG=_env("VOICE_INPUT_LANG", "en-IN"),
        VOICE_RESPONSE_LANG=_env("VOICE_RESPONSE_LANG", "en-IN"),
        VOICE_RATE=float(_env("VOICE_RATE", "1.0") or 1.0),
        VOICE_PITCH=float(_env("VOICE_PITCH", "1.0") or 1.0),
        SECRET_KEY=_env("SECRET_KEY", "change-me"),
        ACCESS_TOKEN_EXPIRE_MINUTES=_env_int("ACCESS_TOKEN_EXPIRE_MINUTES", 1440),
        ADMIN_FIRST_EMAIL=_env("ADMIN_FIRST_EMAIL", "vijay@shivamitcs.com"),
        ADMIN_FIRST_PASSWORD=_env("ADMIN_FIRST_PASSWORD", "change-me"),
        JWT_ALGORITHM=_env("JWT_ALGORITHM", "HS256"),
        TRACING_ENABLED=_env_bool("TRACING_ENABLED", False),
        LANGFUSE_PUBLIC_KEY=_env("LANGFUSE_PUBLIC_KEY"),
        LANGFUSE_SECRET_KEY=_env("LANGFUSE_SECRET_KEY"),
        LANGFUSE_HOST=_env("LANGFUSE_HOST", "http://localhost:3000"),
    )


# Convenience singleton
settings = get_settings()