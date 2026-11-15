"""
KnowVault V2 — Supreme Legal Advisor
====================================
core/db.py — async PostgreSQL connection pool over psycopg3.

- Windows: a WindowsSelectorEventLoopPolicy is REQUIRED for psycopg3/
  uvloop on Windows Selector loops. We set it at import to be resilient.
- Provides `pool()` (lazy singleton), `fetch`, `fetchrow`, `execute`.
- Tenancy is enforced at the SQL layer: every query scopes by tenant_id.
"""
from __future__ import annotations

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from typing import Any, Optional, Sequence

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool as _Pool

from .config import settings

log = logging.getLogger("knowvault.db")

# Windows host — psycopg sync-PC / event-loop hygiene.
if hasattr(asyncio, "WindowsSelectorEventLoopPolicy"):
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:  # pragma: no cover — non-Windows
        pass

# JSONB columns: psycopg3 serialises Python dict/list to PostgreSQL jsonb
# automatically when the target column is jsonb. We additionally allow an
# explicit Jsonb wrapper for the rare case of a json/jsonb cast target.
# (No manual adapter registration needed — avoids fragile internals.)

# psycopg3 ships a Jsonb type; import kept for explicitness in queries.
from psycopg.types.json import Jsonb as Jsonb  # noqa: F401


_pool: Optional[_Pool] = None


async def _ensure_pool() -> _Pool:
    """Create the shared connection pool once (lazy singleton)."""
    global _pool
    if _pool is None:
        log.info("Creating async DB pool -> %s", settings.DATABASE_URL.split("@")[-1])
        _pool = _Pool(
            settings.DATABASE_URL,
            min_size=settings.DB_POOL_MIN,
            max_size=settings.DB_POOL_MAX,
            open=False,  # open lazily on first acquire
            kwargs={"row_factory": dict_row},
        )
        await _pool.open()
    return _pool


@asynccontextmanager
async def connection():
    """Yield a single pooled connection (autocommit) with safe teardown."""
    pool = await _ensure_pool()
    async with pool.connection() as conn:
        yield conn


@asynccontextmanager
async def transaction():
    """Yield a transaction-aware connection that rolls back on error."""
    pool = await _ensure_pool()
    async with pool.connection() as conn:
        try:
            yield conn
            await conn.commit()
        except Exception:
            await conn.rollback()
            raise


async def fetch(sql: str, params: Sequence[Any] = ()) -> list[dict]:
    """Run a SELECT / returning query, return list of dict rows."""
    async with connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute(sql, tuple(params) if params else ())
            return await cur.fetchall()


async def fetchrow(sql: str, params: Sequence[Any] = ()) -> Optional[dict]:
    """Run a query returning at most one dict row."""
    rows = await fetch(sql, params)
    return rows[0] if rows else None


async def execute(sql: str, params: Sequence[Any] = ()) -> None:
    """Run a write query (inside its own transaction for durability)."""
    async with transaction() as conn:
        async with conn.cursor() as cur:
            await cur.execute(sql, tuple(params) if params else ())


def rows_to_json(rows: Sequence[dict]) -> list[dict]:
    """Deep-convert any non-serialisable (Decimal, bytes) values to JSON-safe."""
    return json.loads(json.dumps(rows, default=str))


async def close_pool() -> None:
    """Shut down the pool on app shutdown."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
        log.info("DB pool closed.")