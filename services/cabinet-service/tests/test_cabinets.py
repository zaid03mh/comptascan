"""Tests for cabinets and comptables routes."""

from __future__ import annotations

import uuid
import pytest
from httpx import AsyncClient

from app.models.cabinet import Cabinet
from shared.security import Role


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "cabinet-service"}


@pytest.mark.asyncio
async def test_create_and_get_cabinet(client: AsyncClient):
    # Création d'un cabinet
    create_resp = await client.post(
        "/api/cabinets",
        json={
            "nom": "Cabinet Test & Associés",
            "siren": "987654321",
            "email": "contact@cabinet-test.fr",
            "ville": "Lyon",
            "code_postal": "69002",
        },
    )
    assert create_resp.status_code == 201
    cab_data = create_resp.json()
    assert cab_data["nom"] == "Cabinet Test & Associés"
    cabinet_id = cab_data["id"]

    # Consultation du cabinet
    # Un admin ou comptable peut consulter
    from tests.conftest import create_test_token
    admin_token = create_test_token(uuid.uuid4(), uuid.UUID(cabinet_id), Role.ADMIN_CABINET)

    get_resp = await client.get(
        f"/api/cabinets/{cabinet_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["email"] == "contact@cabinet-test.fr"


@pytest.mark.asyncio
async def test_get_current_cabinet(
    client: AsyncClient, sample_cabinet: Cabinet, comptable_auth_headers: dict[str, str]
):
    response = await client.get("/api/cabinets/current", headers=comptable_auth_headers)
    assert response.status_code == 200
    assert response.json()["id"] == str(sample_cabinet.id)
    assert response.json()["nom"] == sample_cabinet.nom


@pytest.mark.asyncio
async def test_create_and_list_comptables(
    client: AsyncClient, sample_cabinet: Cabinet, admin_auth_headers: dict[str, str]
):
    # Admin adds a new comptable
    user_id = str(uuid.uuid4())
    create_resp = await client.post(
        "/api/comptables",
        headers=admin_auth_headers,
        json={
            "cabinet_id": str(sample_cabinet.id),
            "user_id": user_id,
            "email": "sophie.compta@expertise-fiduciaire.fr",
            "nom": "Bernard",
            "prenom": "Sophie",
            "role": Role.COMPTABLE,
        },
    )
    assert create_resp.status_code == 201
    data = create_resp.json()
    assert data["nom"] == "Bernard"
    assert data["actif"] is True

    # List comptables
    list_resp = await client.get("/api/comptables", headers=admin_auth_headers)
    assert list_resp.status_code == 200
    comptables = list_resp.json()
    assert len(comptables) >= 1
    assert any(c["email"] == "sophie.compta@expertise-fiduciaire.fr" for c in comptables)

