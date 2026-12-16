"""Pytest fixtures for auth-service tests."""

from __future__ import annotations

import os
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

import asyncio
import uuid
from collections.abc import AsyncGenerator
from typing import Any

import pytest
import pytest_asyncio
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app
from app.models.user import StatutCompte, User
from app.services.password import hash_password
from shared.security import Role

# Generate RSA keys for testing in-memory
_test_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_test_priv_pem = _test_private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption(),
).decode("utf-8")
_test_pub_pem = _test_private_key.public_key().public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo,
).decode("utf-8")

settings.JWT_PRIVATE_KEY = _test_priv_pem
settings.JWT_PUBLIC_KEY = _test_pub_pem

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


@pytest_asyncio.fixture(scope="session", autouse=True)
def setup_jwt_env():
    import app.services.token_service as ts
    import shared.security as ss

    ts._private_key_cache = _test_priv_pem
    ts._public_key_cache = _test_pub_pem
    ss._public_key_cache = _test_pub_pem
    yield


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
    from app.core.login_throttle import login_throttle, reset_throttle

    login_throttle.reset()  # chaque test repart sans échecs de connexion enregistrés
    reset_throttle.reset()

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def sample_cabinet_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest_asyncio.fixture
async def active_user(db_session: AsyncSession, sample_cabinet_id: uuid.UUID) -> User:
    user = User(
        id=uuid.uuid4(),
        cabinet_id=sample_cabinet_id,
        email="client@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.CLIENT,
        statut=StatutCompte.ACTIF,
        nom="Dupont",
        prenom="Jean",
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession, sample_cabinet_id: uuid.UUID) -> User:
    user = User(
        id=uuid.uuid4(),
        cabinet_id=sample_cabinet_id,
        email="expert@cabinet.fr",
        hashed_password=hash_password("AdminSecure2026!"),
        role=Role.ADMIN_CABINET,
        statut=StatutCompte.ACTIF,
        nom="Expert",
        prenom="Claire",
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user
