"""
KnowVault V2 — Supreme Legal Advisor
====================================
core/security.py — JWT auth + password hashing.

Two role tiers:
  superadmin  -> platform-wide (creates tenants, configures everything)
  admin/member-> scoped to one tenant (chat + their tenant's admin)

Hashing uses PBKDF2 via hashlib (stdlib, no bcrypt dependency) with per-user
salt + 210k iterations — safe and portable. JWT signed with settings.SECRET_KEY.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import time
import uuid
from typing import Optional

from .config import settings


# ---------------------------------------------------------------------------
# Password hashing (PBKDF2-HMAC-SHA256)
# ---------------------------------------------------------------------------
_ITERATIONS = 210_000

def hash_password(password: str) -> str:
    """Return 'pbkdf2$<iterations>$<salt-hex>$<hash-hex>'."""
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
    return f"pbkdf2${_ITERATIONS}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Constant-time verify of a stored hash string."""
    parts = stored.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2":
        return False
    iterations = int(parts[1])
    salt = bytes.fromhex(parts[2])
    expected = bytes.fromhex(parts[3])
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return hmac.compare_digest(dk, expected)


# ---------------------------------------------------------------------------
# JWT creation/validation
# ---------------------------------------------------------------------------
def _b64(data: bytes) -> str:
    import base64
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def create_token(payload: dict, expires_minutes: int = None) -> str:
    """Sign a JWT (HMAC-SHA256) with expiry."""
    expires_minutes = expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES
    header = {"alg": "HS256", "typ": "JWT"}
    body = {**payload, "iat": int(time.time()), "exp": int(time.time()) + expires_minutes * 60,
            "jti": str(uuid.uuid4())}
    import json
    h = _b64(json.dumps(header, separators=(",", ":")).encode())
    b = _b64(json.dumps(body, separators=(",", ":")).encode())
    sig = hmac.new(settings.SECRET_KEY.encode(), f"{h}.{b}".encode(), "sha256").digest()
    return f"{h}.{b}.{_b64(sig)}"


def decode_token(token: str) -> Optional[dict]:
    """Validate + return body, or None if invalid/expired."""
    import base64
    try:
        h, b, sig = token.split(".")
        expect = hmac.new(settings.SECRET_KEY.encode(), f"{h}.{b}".encode(), "sha256").digest()
        given = base64.urlsafe_b64decode(sig + "=" * (-len(sig) % 4))
        if not hmac.compare_digest(expect, given):
            return None
        import json
        body = json.loads(base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)))
        if body.get("exp", 0) < time.time():
            return None
        return body
    except Exception:
        return None