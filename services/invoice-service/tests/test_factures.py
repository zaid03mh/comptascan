"""Tests for facture lifecycle (upload, OCR extraction consumer, get, correct, validate, reject, export)."""

from __future__ import annotations

import io
import uuid
from datetime import datetime, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.events.consumers import handle_invoice_extracted
from app.models.facture import Facture, StatutFacture
from shared.events import InvoiceExtracted


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "invoice-service"}


@pytest.mark.asyncio
async def test_upload_facture_mobile_client(
    client: AsyncClient, client_auth_headers: dict[str, str], cabinet_id: uuid.UUID, client_user_id: uuid.UUID
):
    # Simulates mobile user capturing invoice photo (cf. Stitch Scan de facture)
    fake_image_bytes = b"FAKE_JPEG_IMAGE_CONTENT_FOR_TESTING"
    files = {"file": ("facture_total.jpg", io.BytesIO(fake_image_bytes), "image/jpeg")}

    response = await client.post(
        "/api/factures/upload",
        headers=client_auth_headers,
        files=files,
    )
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["statut"] == StatutFacture.RECUE
    assert data["cabinet_id"] == str(cabinet_id)
    assert data["client_id"] == str(client_user_id)
    assert "facture_total.jpg" in data["filename"]


@pytest.mark.asyncio
async def test_extraction_consumer_and_get_details(
    client: AsyncClient,
    db_session: AsyncSession,
    cabinet_id: uuid.UUID,
    client_user_id: uuid.UUID,
    client_auth_headers: dict[str, str],
):
    # 1. Create a received invoice in DB
    facture = Facture(
        id=uuid.uuid4(),
        cabinet_id=cabinet_id,
        client_id=client_user_id,
        statut=StatutFacture.RECUE,
        storage_path=f"{cabinet_id}/{client_user_id}/2026/11/ticket.jpg",
        filename="ticket.jpg",
        mime_type="image/jpeg",
    )
    db_session.add(facture)
    await db_session.commit()

    # 2. Simulate pipeline OCR + LLM publishing invoice.extracted (cf. Stitch Détail du justificatif - TotalEnergies)
    extraction_event = InvoiceExtracted(
        invoice_id=facture.id,
        cabinet_id=cabinet_id,
        fournisseur="TotalEnergies",
        numero="FA-2026-9941",
        date_facture=datetime(2026, 10, 15, 12, 0, 0, tzinfo=timezone.utc),
        montant_ht=40.42,
        montant_tva=8.08,
        montant_ttc=48.50,
        devise="EUR",
        confidence_score=0.98,
        lignes=[
            {
                "description": "Carburant Excellium Diesel",
                "quantite": 25.0,
                "prix_unitaire_ht": 1.6168,
                "taux_tva": 20.0,
                "montant_ttc": 48.50,
            }
        ],
        extracted_at=datetime.now(timezone.utc),
    )
    await handle_invoice_extracted(extraction_event, session=db_session)

    # 3. Client checks detail
    detail_resp = await client.get(
        f"/api/factures/{facture.id}",
        headers=client_auth_headers,
    )
    assert detail_resp.status_code == 200
    facture_data = detail_resp.json()
    assert facture_data["statut"] == StatutFacture.A_VALIDER
    assert facture_data["fournisseur"] == "TotalEnergies"
    assert facture_data["montant_ttc"] == 48.50
    assert len(facture_data["lignes"]) == 1
    assert facture_data["lignes"][0]["description"] == "Carburant Excellium Diesel"
    assert facture_data["image_url"] is not None


@pytest.mark.asyncio
async def test_correct_and_validate_facture(
    client: AsyncClient,
    db_session: AsyncSession,
    cabinet_id: uuid.UUID,
    client_user_id: uuid.UUID,
    comptable_auth_headers: dict[str, str],
):
    # Invoice created and extracted
    facture = Facture(
        id=uuid.uuid4(),
        cabinet_id=cabinet_id,
        client_id=client_user_id,
        statut=StatutFacture.A_VALIDER,
        storage_path="path/to/invoice.jpg",
        filename="invoice.jpg",
        fournisseur="TotalEnergies Erreur",
        montant_ttc=50.00,
    )
    db_session.add(facture)
    await db_session.commit()

    # Comptable corrects the supplier name and category
    correct_resp = await client.put(
        f"/api/factures/{facture.id}",
        headers=comptable_auth_headers,
        json={
            "fournisseur": "TotalEnergies Marketing France",
            "categorie": "Carburant & Déplacements",
            "montant_ht": 41.67,
            "montant_tva": 8.33,
            "montant_ttc": 50.00,
        },
    )
    assert correct_resp.status_code == 200
    assert correct_resp.json()["fournisseur"] == "TotalEnergies Marketing France"
    assert correct_resp.json()["categorie"] == "Carburant & Déplacements"

    # Comptable validates the invoice
    validate_resp = await client.post(
        f"/api/factures/{facture.id}/valider",
        headers=comptable_auth_headers,
        json={"action": "VALIDER"},
    )
    assert validate_resp.status_code == 200
    assert validate_resp.json()["statut"] == StatutFacture.VALIDEE
    assert validate_resp.json()["validee_par"] is not None


@pytest.mark.asyncio
async def test_reject_facture_with_reason(
    client: AsyncClient,
    db_session: AsyncSession,
    cabinet_id: uuid.UUID,
    client_user_id: uuid.UUID,
    comptable_auth_headers: dict[str, str],
):
    facture = Facture(
        id=uuid.uuid4(),
        cabinet_id=cabinet_id,
        client_id=client_user_id,
        statut=StatutFacture.A_VALIDER,
        storage_path="path/to/flou.jpg",
        filename="flou.jpg",
    )
    db_session.add(facture)
    await db_session.commit()

    # Comptable rejects the invoice
    reject_resp = await client.post(
        f"/api/factures/{facture.id}/valider",
        headers=comptable_auth_headers,
        json={
            "action": "REJETER",
            "motif_rejet": "Ticket illisible, merci de reprendre une photo nette",
        },
    )
    assert reject_resp.status_code == 200
    assert reject_resp.json()["statut"] == StatutFacture.REJETEE
    assert "Ticket illisible" in reject_resp.json()["motif_rejet"]


@pytest.mark.asyncio
async def test_export_factures(
    client: AsyncClient,
    db_session: AsyncSession,
    cabinet_id: uuid.UUID,
    client_user_id: uuid.UUID,
    comptable_auth_headers: dict[str, str],
):
    facture = Facture(
        id=uuid.uuid4(),
        cabinet_id=cabinet_id,
        client_id=client_user_id,
        statut=StatutFacture.VALIDEE,
        storage_path="path/to/facture.jpg",
        filename="facture.jpg",
        fournisseur="Orange Pro",
        numero_facture="FAC-ORANGE-2026",
        montant_ht=50.0,
        montant_tva=10.0,
        montant_ttc=60.0,
    )
    db_session.add(facture)
    await db_session.commit()

    # CSV Export
    csv_resp = await client.get("/api/factures/export/download?format=csv", headers=comptable_auth_headers)
    assert csv_resp.status_code == 200
    assert "Orange Pro" in csv_resp.text
    assert "FAC-ORANGE-2026" in csv_resp.text

    # JSON Export
    json_resp = await client.get("/api/factures/export/download?format=json", headers=comptable_auth_headers)
    assert json_resp.status_code == 200
    assert "Orange Pro" in json_resp.text


@pytest.mark.asyncio
async def test_raw_image_requires_auth_and_ownership(
    client: AsyncClient,
    client_auth_headers: dict[str, str],
    comptable_auth_headers: dict[str, str],
    cabinet_id: uuid.UUID,
):
    from conftest import create_test_token
    from shared.security import Role

    image_bytes = b"FAKE_JPEG_IMAGE_FOR_RAW_ENDPOINT"
    upload = await client.post(
        "/api/factures/upload",
        headers=client_auth_headers,
        files={"file": ("ticket.jpg", io.BytesIO(image_bytes), "image/jpeg")},
    )
    facture_id = upload.json()["id"]

    # Sans jeton : refusé
    anonymous = await client.get(f"/api/factures/{facture_id}/raw")
    assert anonymous.status_code in (401, 403)

    # Le client propriétaire et le comptable du cabinet y ont accès
    owner = await client.get(f"/api/factures/{facture_id}/raw", headers=client_auth_headers)
    assert owner.status_code == 200
    assert owner.content == image_bytes
    comptable = await client.get(f"/api/factures/{facture_id}/raw", headers=comptable_auth_headers)
    assert comptable.status_code == 200

    # Un autre client du même cabinet ne voit pas la pièce
    other_token = create_test_token(uuid.uuid4(), cabinet_id, Role.CLIENT)
    other = await client.get(
        f"/api/factures/{facture_id}/raw",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert other.status_code == 404


@pytest.mark.asyncio
async def test_suspended_client_cannot_upload(
    client: AsyncClient,
    db_session: AsyncSession,
    client_auth_headers: dict[str, str],
    cabinet_id: uuid.UUID,
    client_user_id: uuid.UUID,
):
    from app.events.consumers import handle_client_status_changed
    from shared.events import ClientStatusChanged

    def status_event(statut: str) -> ClientStatusChanged:
        return ClientStatusChanged(
            client_id=client_user_id,
            cabinet_id=cabinet_id,
            statut=statut,
            changed_at=datetime.now(timezone.utc),
        )

    def upload():
        return client.post(
            "/api/factures/upload",
            headers=client_auth_headers,
            files={"file": ("ticket.jpg", io.BytesIO(b"FAKE"), "image/jpeg")},
        )

    await handle_client_status_changed(status_event("SUSPENDU"), session=db_session)
    refused = await upload()
    assert refused.status_code == 403

    await handle_client_status_changed(status_event("ACTIF"), session=db_session)
    accepted = await upload()
    assert accepted.status_code == 201
