"""Pytest fixtures for notification-service tests."""

from __future__ import annotations

import os
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from jose import jwt

import shared.security as ss
from shared.security import Role

# Load or generate RSA keys for test tokens
keys_dir = Path(__file__).resolve().parents[3] / "infra" / "keys"
priv_file = keys_dir / "private.pem"
pub_file = keys_dir / "public.pem"

if priv_file.is_file() and pub_file.is_file():
    _test_priv_pem = priv_file.read_text(encoding="utf-8")
    _test_pub_pem = pub_file.read_text(encoding="utf-8")
else:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    _key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    _test_priv_pem = _key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    _test_pub_pem = _key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

os.environ["JWT_PUBLIC_KEY"] = _test_pub_pem
ss._public_key_cache = _test_pub_pem


def create_test_token(user_id: uuid.UUID, cabinet_id: uuid.UUID, role: Role) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(user_id),
        "cabinet_id": str(cabinet_id),
        "role": str(role),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=15)).timestamp()),
    }
    return jwt.encode(claims, _test_priv_pem, algorithm="RS256")


@pytest.fixture(scope="session", autouse=True)
def setup_jwt_env():
    ss._public_key_cache = _test_pub_pem
    yield


@pytest_asyncio.fixture
async def cabinet_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest_asyncio.fixture
async def user_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest_asyncio.fixture
async def auth_token(user_id: uuid.UUID, cabinet_id: uuid.UUID) -> str:
    return create_test_token(user_id=user_id, cabinet_id=cabinet_id, role=Role.CLIENT)


@pytest_asyncio.fixture
async def auth_headers(auth_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {auth_token}"}


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    from app.main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

