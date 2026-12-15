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
            "ice": "000000000000001",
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
    assert get_resp.json()["ice"] == "000000000000001"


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
            "ice": "000000000000002",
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
            "ice": "000000000000003",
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
            "ice": "000000000000004",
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



@pytest.mark.asyncio
async def test_client_ice_must_have_15_digits(
    client: AsyncClient, sample_cabinet: Cabinet, comptable_auth_headers: dict[str, str]
):
    base = {"cabinet_id": str(sample_cabinet.id), "nom": "Atlas SARL", "email_contact": "atlas@sarl.ma"}
    bad = await client.post("/api/clients", headers=comptable_auth_headers, json={**base, "ice": "552081317"})
    assert bad.status_code == 422

    ok = await client.post(
        "/api/clients",
        headers=comptable_auth_headers,
        json={**base, "ice": "001 525 487 000 012", "identifiant_fiscal": "40123456", "registre_commerce": "RC 12345 Casablanca"},
    )
    assert ok.status_code == 201
    assert ok.json()["ice"] == "001525487000012"
    assert ok.json()["identifiant_fiscal"] == "40123456"


@pytest.mark.asyncio
async def test_comptable_portfolio_scope_and_assignment(
    client: AsyncClient, sample_cabinet: Cabinet, admin_auth_headers: dict[str, str], db_session
):
    from app.models.comptable import Comptable
    from app.models.outbox import OutboxEvent
    from sqlalchemy import select

    fiches, headers = {}, {}
    for nom in ("amina", "youssef"):
        user_id = uuid.uuid4()
        fiche = Comptable(cabinet_id=sample_cabinet.id, user_id=user_id, email=f"{nom}@cab.ma", nom=nom, prenom=nom)
        db_session.add(fiche)
        await db_session.commit()
        fiches[nom] = fiche.id
        token = create_test_token(user_id=user_id, cabinet_id=sample_cabinet.id, role=Role.COMPTABLE)
        headers[nom] = {"Authorization": f"Bearer {token}"}

    def payload(nom, **extra):
        return {"cabinet_id": str(sample_cabinet.id), "nom": nom, "email_contact": f"{nom.lower()}@x.ma", **extra}

    # L'admin affecte ; un comptable qui crée un client en devient le comptable
    a = await client.post("/api/clients", headers=admin_auth_headers,
                          json=payload("Atlas", comptable_affecte_id=str(fiches["amina"])))
    assert a.status_code == 201
    libre = await client.post("/api/clients", headers=admin_auth_headers, json=payload("Libre"))
    y = await client.post("/api/clients", headers=headers["youssef"], json=payload("Rif"))
    assert y.json()["comptable_affecte_id"] == str(fiches["youssef"])

    noms = lambda r: sorted(c["nom"] for c in r.json())  # noqa: E731
    assert noms(await client.get("/api/clients", headers=headers["amina"])) == ["Atlas", "Libre"]
    assert noms(await client.get("/api/clients", headers=headers["youssef"])) == ["Libre", "Rif"]
    assert len((await client.get("/api/clients", headers=admin_auth_headers)).json()) == 3
    assert (await client.get(f"/api/clients/{a.json()['id']}", headers=headers["youssef"])).status_code == 404

    # Seul l'admin réaffecte
    forbidden = await client.put(f"/api/clients/{libre.json()['id']}", headers=headers["amina"],
                                 json={"comptable_affecte_id": str(fiches["amina"])})
    assert forbidden.status_code == 403

    events = (await db_session.execute(select(OutboxEvent).where(OutboxEvent.routing_key == "client.assigned"))).scalars().all()
    assert len(events) == 2
