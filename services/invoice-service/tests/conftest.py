"""Pytest fixtures for invoice-service tests."""

from __future__ import annotations

import os
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

import asyncio
import shutil
import tempfile
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from jose import jwt
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app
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

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    echo=False,
    future=True,
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

import app.core.database as db_module
db_module.engine = test_engine
db_module.async_session_maker = TestingSessionLocal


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


@pytest.fixture(scope="session", autouse=True)
def setup_temp_storage():
    temp_dir = tempfile.mkdtemp()
    settings.LOCAL_STORAGE_PATH = temp_dir
    from app.api.deps import _storage_service
    _storage_service._storage.local_path = Path(temp_dir)
    yield
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestingSessionLocal() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def cabinet_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest_asyncio.fixture
async def client_user_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest_asyncio.fixture
async def comptable_user_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest_asyncio.fixture
async def client_auth_headers(client_user_id: uuid.UUID, cabinet_id: uuid.UUID) -> dict[str, str]:
    token = create_test_token(user_id=client_user_id, cabinet_id=cabinet_id, role=Role.CLIENT)
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def comptable_auth_headers(comptable_user_id: uuid.UUID, cabinet_id: uuid.UUID) -> dict[str, str]:
    token = create_test_token(user_id=comptable_user_id, cabinet_id=cabinet_id, role=Role.COMPTABLE)
    return {"Authorization": f"Bearer {token}"}
