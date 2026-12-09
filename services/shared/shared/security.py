"""JWT RS256 verification and FastAPI security dependencies."""

from __future__ import annotations

import os
from enum import StrEnum
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel

# ── Configuration ──────────────────────────────────

JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "RS256")
JWT_PUBLIC_KEY_PATH = os.getenv("JWT_PUBLIC_KEY_PATH", "./infra/keys/public.pem")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
JWT_REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "7"))

_public_key_cache: str | None = None


def _get_public_key() -> str:
    """Load and cache the RS256 public key from environment or disk."""
    global _public_key_cache  # noqa: PLW0603
    if _public_key_cache is not None:
        return _public_key_cache

    env_key = os.getenv("JWT_PUBLIC_KEY")
    if env_key:
        _public_key_cache = env_key
        return _public_key_cache

    from pathlib import Path
    path = Path(JWT_PUBLIC_KEY_PATH)
    if not path.is_file():
        # Check relative to monorepo root
        root_path = Path(__file__).resolve().parents[3] / "infra" / "keys" / "public.pem"
        if root_path.is_file():
            path = root_path

    with open(path) as fh:
        _public_key_cache = fh.read()
    return _public_key_cache


# ── Roles ──────────────────────────────────────────


class Role(StrEnum):
    ADMIN_CABINET = "ADMIN_CABINET"
    COMPTABLE = "COMPTABLE"
    CLIENT = "CLIENT"


# ── Token payload model ───────────────────────────


class TokenPayload(BaseModel):
    sub: str  # user id
    role: Role
    cabinet_id: str
    exp: int | None = None


# ── Bearer scheme ──────────────────────────────────

_bearer_scheme = HTTPBearer(auto_error=True)

_credentials_exception = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


def _decode_token(token: str) -> TokenPayload:
    """Decode and validate a JWT access token, returning the payload."""
    try:
        payload = jwt.decode(
            token,
            _get_public_key(),
            algorithms=[JWT_ALGORITHM],
        )
        return TokenPayload(**payload)
    except (JWTError, KeyError, ValueError) as exc:
        raise _credentials_exception from exc


# ── FastAPI dependencies ───────────────────────────


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_bearer_scheme)],
) -> TokenPayload:
    """Dependency – returns the authenticated user's token payload."""
    return _decode_token(credentials.credentials)


def require_role(*allowed_roles: Role):
    """Dependency factory – restricts the endpoint to the given roles.

    Usage::

        @router.get("/admin", dependencies=[Depends(require_role(Role.ADMIN_CABINET))])
        async def admin_only(): ...
    """

    async def _check_role(
        current_user: Annotated[TokenPayload, Depends(get_current_user)],
    ) -> TokenPayload:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user

    return Depends(_check_role)
