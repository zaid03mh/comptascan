"""Token generation, hashing and verification services for auth-service."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.core.config import settings
from jose import jwt
from shared.security import Role

_private_key_cache: str | None = None
_public_key_cache: str | None = None


def get_private_key() -> str:
    """Load and cache the RS256 private key."""
    global _private_key_cache  # noqa: PLW0603
    if _private_key_cache is not None:
        return _private_key_cache

    if settings.JWT_PRIVATE_KEY:
        _private_key_cache = settings.JWT_PRIVATE_KEY
        return _private_key_cache

    path = Path(settings.JWT_PRIVATE_KEY_PATH)
    if not path.is_file():
        # Try relative to repo root if run from subfolder
        repo_relative = Path(__file__).resolve().parents[3] / "infra" / "keys" / "private.pem"
        if repo_relative.is_file():
            path = repo_relative

    with open(path, "r", encoding="utf-8") as f:
        _private_key_cache = f.read()

    return _private_key_cache


def get_public_key() -> str:
    """Load and cache the RS256 public key."""
    global _public_key_cache  # noqa: PLW0603
    if _public_key_cache is not None:
        return _public_key_cache

    if settings.JWT_PUBLIC_KEY:
        _public_key_cache = settings.JWT_PUBLIC_KEY
        return _public_key_cache

    path = Path(settings.JWT_PUBLIC_KEY_PATH)
    if not path.is_file():
        repo_relative = Path(__file__).resolve().parents[3] / "infra" / "keys" / "public.pem"
        if repo_relative.is_file():
            path = repo_relative

    with open(path, "r", encoding="utf-8") as f:
        _public_key_cache = f.read()

    return _public_key_cache


def create_access_token(
    user_id: uuid.UUID,
    cabinet_id: uuid.UUID,
    role: Role,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed RS256 JWT access token."""
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)

    claims = {
        "sub": str(user_id),
        "cabinet_id": str(cabinet_id),
        "role": str(role),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }

    token = jwt.encode(
        claims,
        get_private_key(),
        algorithm=settings.JWT_ALGORITHM,
    )
    return token


def generate_opaque_token() -> str:
    """Generate a high-entropy URL-safe token."""
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    """Hash an opaque token using SHA-256 for secure database storage."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

