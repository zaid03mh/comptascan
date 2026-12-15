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
async def test_create_and_get_cabinet(client: AsyncClient, db_session):
    from app.repositories.cabinet_repository import CabinetRepository
    from app.schemas.cabinet import CabinetCreate
    from app.services.cabinet_service import CabinetService
    from tests.conftest import create_test_token

    # La création passe par la ligne de commande (service), plus par l'API publique
    public = await client.post("/api/cabinets", json={"nom": "Pirate", "email": "x@y.fr"})
    assert public.status_code in (404, 405)

    cabinet = await CabinetService(CabinetRepository(db_session)).create_cabinet(
        CabinetCreate(nom="Cabinet Test & Associés", email="contact@cabinet-test.fr", ville="Lyon")
    )
    admin_token = create_test_token(uuid.uuid4(), cabinet.id, Role.ADMIN_CABINET)
    headers = {"Authorization": f"Bearer {admin_token}"}

    get_resp = await client.get(f"/api/cabinets/{cabinet.id}", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["email"] == "contact@cabinet-test.fr"

    # Un admin d'un autre cabinet ne voit ni ne modifie ce cabinet
    other = create_test_token(uuid.uuid4(), uuid.uuid4(), Role.ADMIN_CABINET)
    other_headers = {"Authorization": f"Bearer {other}"}
    assert (await client.get(f"/api/cabinets/{cabinet.id}", headers=other_headers)).status_code == 404
    put = await client.put(f"/api/cabinets/{cabinet.id}", headers=other_headers, json={"nom": "Volé"})
    assert put.status_code == 404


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

