"""Tests for client management and access status routes."""

from __future__ import annotations

import uuid
import pytest
from httpx import AsyncClient

from app.models.cabinet import Cabinet
from app.models.client import StatutClient
from shared.security import Role
from tests.conftest import create_test_token


@pytest.mark.asyncio
async def test_create_and_get_client(
    client: AsyncClient, sample_cabinet: Cabinet, comptable_auth_headers: dict[str, str]
):
    # Create client (ex: Nova Ingénierie SA from Stitch design)
    create_resp = await client.post(
        "/api/clients",
        headers=comptable_auth_headers,
        json={
            "cabinet_id": str(sample_cabinet.id),
            "nom": "Nova Ingénierie SA",
            "siren": "552081317",
            "forme_juridique": "SA",
            "email_contact": "compta@nova-ingenierie.fr",
            "telephone": "0142685500",
            "adresse": "12 rue de la Paix",
            "code_postal": "75002",
            "ville": "Paris",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["nom"] == "Nova Ingénierie SA"
    assert created["statut"] == StatutClient.ACTIF
    client_id = created["id"]

    # Get client details
    get_resp = await client.get(
        f"/api/clients/{client_id}",
        headers=comptable_auth_headers,
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["siren"] == "552081317"


@pytest.mark.asyncio
async def test_list_clients_filtering(
    client: AsyncClient, sample_cabinet: Cabinet, comptable_auth_headers: dict[str, str], db_session
):
    # Create an active client
    await client.post(
        "/api/clients",
        headers=comptable_auth_headers,
        json={
            "cabinet_id": str(sample_cabinet.id),
            "nom": "Client Actif SAS",
            "siren": "111222333",
            "email_contact": "actif@sas.fr",
        },
    )

    # Create a second client
    c2_resp = await client.post(
        "/api/clients",
        headers=comptable_auth_headers,
        json={
            "cabinet_id": str(sample_cabinet.id),
            "nom": "Client Suspendu SARL",
            "siren": "444555666",
            "email_contact": "suspendu@sarl.fr",
        },
    )
    c2_id = c2_resp.json()["id"]

    # Suspend second client
    suspend_resp = await client.patch(
        f"/api/clients/{c2_id}/statut",
        headers=comptable_auth_headers,
        json={
            "statut": StatutClient.SUSPENDU,
            "motif": "Défaut de paiement de la lettre de mission",
        },
    )
    assert suspend_resp.status_code == 200
    assert suspend_resp.json()["statut"] == StatutClient.SUSPENDU
    assert suspend_resp.json()["motif_suspension"] == "Défaut de paiement de la lettre de mission"

    # La suspension est forcément propagée : événements enregistrés avec le changement
    from app.models.outbox import OutboxEvent
    from sqlalchemy import select

    keys = [e.routing_key for e in (await db_session.execute(select(OutboxEvent))).scalars().all()]
    assert keys.count("client.status_changed") == 3  # 2 créations + 1 suspension
    assert keys.count("client.suspended") == 1

    # Filter clients by ACTIF
    list_actif = await client.get(
        "/api/clients?statut=ACTIF",
        headers=comptable_auth_headers,
    )
    assert list_actif.status_code == 200
    actif_names = [c["nom"] for c in list_actif.json()]
    assert "Client Actif SAS" in actif_names
    assert "Client Suspendu SARL" not in actif_names

    # Filter clients by SUSPENDU
    list_suspendu = await client.get(
        "/api/clients?statut=SUSPENDU",
        headers=comptable_auth_headers,
    )
    assert list_suspendu.status_code == 200
    suspendu_names = [c["nom"] for c in list_suspendu.json()]
    assert "Client Suspendu SARL" in suspendu_names
    assert "Client Actif SAS" not in suspendu_names


@pytest.mark.asyncio
async def test_cross_cabinet_isolation(
    client: AsyncClient, sample_cabinet: Cabinet, comptable_auth_headers: dict[str, str]
):
    # Create client in sample_cabinet
    c_resp = await client.post(
        "/api/clients",
        headers=comptable_auth_headers,
        json={
            "cabinet_id": str(sample_cabinet.id),
            "nom": "Entreprise Protégée",
            "siren": "999888777",
            "email_contact": "contact@protegee.fr",
        },
    )
    client_id = c_resp.json()["id"]

    # Other cabinet comptable attempts to access this client
    other_cabinet_id = uuid.uuid4()
    other_token = create_test_token(uuid.uuid4(), other_cabinet_id, Role.COMPTABLE)
    other_headers = {"Authorization": f"Bearer {other_token}"}

    forbidden_resp = await client.get(
        f"/api/clients/{client_id}",
        headers=other_headers,
    )
    assert forbidden_resp.status_code == 404

