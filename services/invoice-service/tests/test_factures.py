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
from shared.security import Role
from tests.conftest import create_test_token


JPEG_MAGIC = b"\xff\xd8\xff\xe0"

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
    fake_image_bytes = JPEG_MAGIC + b"FAKE_JPEG_IMAGE_CONTENT_FOR_TESTING"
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

    image_bytes = JPEG_MAGIC + b"FAKE_JPEG_IMAGE_FOR_RAW_ENDPOINT"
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
            files={"file": ("ticket.jpg", io.BytesIO(JPEG_MAGIC + b"FAKE"), "image/jpeg")},
        )

    await handle_client_status_changed(status_event("SUSPENDU"), session=db_session)
    refused = await upload()
    assert refused.status_code == 403

    await handle_client_status_changed(status_event("ACTIF"), session=db_session)
    accepted = await upload()
    assert accepted.status_code == 201


# ── Sécurité de l'upload ────────────────────────────


@pytest.mark.asyncio
async def test_upload_rejects_non_image_content(client: AsyncClient, client_auth_headers: dict[str, str]):
    # Extension et Content-Type mentent : seul le contenu fait foi
    response = await client.post(
        "/api/factures/upload",
        headers=client_auth_headers,
        files={"file": ("facture.jpg", io.BytesIO(b"<html><script>alert(1)</script></html>"), "image/jpeg")},
    )
    assert response.status_code == 415


@pytest.mark.asyncio
async def test_upload_rejects_oversized_file(client: AsyncClient, client_auth_headers: dict[str, str], monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "MAX_UPLOAD_MB", 1)
    big = JPEG_MAGIC + b"0" * (1024 * 1024 + 1)
    response = await client.post(
        "/api/factures/upload",
        headers=client_auth_headers,
        files={"file": ("big.jpg", io.BytesIO(big), "image/jpeg")},
    )
    assert response.status_code == 413


@pytest.mark.asyncio
async def test_upload_stores_detected_type_not_client_filename(
    client: AsyncClient, client_auth_headers: dict[str, str]
):
    png = b"\x89PNG\r\n\x1a\n" + b"DATA"
    response = await client.post(
        "/api/factures/upload",
        headers=client_auth_headers,
        files={"file": ("../../evil.html", io.BytesIO(png), "text/html")},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["filename"] == "evil.html"

    raw = await client.get(f"/api/factures/{data['id']}/raw", headers=client_auth_headers)
    assert raw.headers["content-type"] == "image/png"
    assert raw.headers["x-content-type-options"] == "nosniff"


@pytest.mark.asyncio
async def test_comptable_cannot_upload_for_client_of_other_cabinet(
    client: AsyncClient,
    db_session: AsyncSession,
    comptable_auth_headers: dict[str, str],
):
    from app.repositories.facture_repository import FactureRepository

    foreign_client = uuid.uuid4()
    await FactureRepository(db_session).set_client_access(foreign_client, uuid.uuid4(), "ACTIF")

    response = await client.post(
        "/api/factures/upload",
        headers=comptable_auth_headers,
        data={"client_id": str(foreign_client)},
        files={"file": ("f.jpg", io.BytesIO(JPEG_MAGIC + b"X"), "image/jpeg")},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_comptable_upload_checks_cabinet_service_when_client_unknown(
    client: AsyncClient,
    comptable_auth_headers: dict[str, str],
    cabinet_id: uuid.UUID,
    monkeypatch,
):
    import app.services.facture_service as fs

    known = uuid.uuid4()
    seen_tokens: list[str] = []

    async def fake_fetch(client_id: uuid.UUID, bearer_token: str) -> str | None:
        seen_tokens.append(bearer_token)
        return "ACTIF" if client_id == known else None

    monkeypatch.setattr(fs, "fetch_client_statut", fake_fetch)

    def upload(target: uuid.UUID):
        return client.post(
            "/api/factures/upload",
            headers=comptable_auth_headers,
            data={"client_id": str(target)},
            files={"file": ("f.jpg", io.BytesIO(JPEG_MAGIC + b"X"), "image/jpeg")},
        )

    assert (await upload(uuid.uuid4())).status_code == 404
    ok = await upload(known)
    assert ok.status_code == 201
    assert ok.json()["cabinet_id"] == str(cabinet_id)
    # Le jeton du comptable est relayé à cabinet-service
    assert seen_tokens[0] == comptable_auth_headers["Authorization"].removeprefix("Bearer ")
    # Deuxième envoi : la projection locale suffit, plus d'appel réseau
    await upload(known)
    assert len(seen_tokens) == 2


def test_csv_export_neutralises_formulas():
    from types import SimpleNamespace

    from app.services.export_service import ExportService

    facture = SimpleNamespace(
        id=uuid.uuid4(), client_id=uuid.uuid4(), statut="A_VALIDER",
        fournisseur='=HYPERLINK("http://x")', numero_facture="+123", date_facture=None,
        date_echeance=None, montant_ht=1.0, montant_tva=0.2, montant_ttc=1.2,
        devise="MAD", categorie=None,
    )
    csv_text = ExportService.export_csv([facture])
    assert "'=HYPERLINK" in csv_text
    assert ";'+123;" in csv_text


# ── Échecs du pipeline ──────────────────────────────


async def _new_facture(db_session, cabinet_id, client_id, statut=StatutFacture.RECUE):
    facture = Facture(
        id=uuid.uuid4(), cabinet_id=cabinet_id, client_id=client_id, statut=statut,
        storage_path="x/y.jpg", filename="y.jpg", mime_type="image/jpeg",
    )
    db_session.add(facture)
    await db_session.commit()
    return facture


@pytest.mark.asyncio
async def test_pipeline_failure_makes_invoice_visible(
    client: AsyncClient, db_session: AsyncSession, comptable_auth_headers: dict[str, str],
    cabinet_id: uuid.UUID, client_user_id: uuid.UUID,
):
    from app.events.consumers import handle_invoice_failed
    from shared.events import InvoiceFailed

    facture = await _new_facture(db_session, cabinet_id, client_user_id)
    await handle_invoice_failed(
        InvoiceFailed(invoice_id=facture.id, cabinet_id=cabinet_id, stage="ocr",
                      reason="ValueError: image illisible", failed_at=datetime.now(timezone.utc)),
        session=db_session,
    )
    data = (await client.get(f"/api/factures/{facture.id}", headers=comptable_auth_headers)).json()
    assert data["statut"] == StatutFacture.ECHEC_EXTRACTION
    assert "image illisible" in data["motif_echec"]


@pytest.mark.asyncio
async def test_failure_or_late_extraction_never_overrides_comptable_work(
    db_session: AsyncSession, cabinet_id: uuid.UUID, client_user_id: uuid.UUID,
):
    from app.events.consumers import handle_invoice_extracted, handle_invoice_failed
    from shared.events import InvoiceFailed

    facture = await _new_facture(db_session, cabinet_id, client_user_id, statut=StatutFacture.VALIDEE)
    await handle_invoice_failed(
        InvoiceFailed(invoice_id=facture.id, cabinet_id=cabinet_id, stage="extraction",
                      reason="timeout", failed_at=datetime.now(timezone.utc)),
        session=db_session,
    )
    await handle_invoice_extracted(
        InvoiceExtracted(invoice_id=facture.id, cabinet_id=cabinet_id, fournisseur="Autre",
                         montant_ttc=1.0, extracted_at=datetime.now(timezone.utc)),
        session=db_session,
    )
    await db_session.refresh(facture)
    assert facture.statut == StatutFacture.VALIDEE
    assert facture.fournisseur is None


# ── Outbox, factures bloquées, relance ──────────────


@pytest.mark.asyncio
async def test_upload_records_event_in_outbox_atomically(
    client: AsyncClient, db_session: AsyncSession, client_auth_headers: dict[str, str],
):
    from app.models.outbox import OutboxEvent
    from sqlalchemy import select

    files = {"file": ("f.jpg", io.BytesIO(JPEG_MAGIC + b"x" * 64), "image/jpeg")}
    facture_id = (await client.post("/api/factures/upload", headers=client_auth_headers, files=files)).json()["id"]

    rows = (await db_session.execute(select(OutboxEvent))).scalars().all()
    assert len(rows) == 1
    assert rows[0].routing_key == "invoice.uploaded"
    assert facture_id in rows[0].payload
    assert rows[0].published_at is None


@pytest.mark.asyncio
async def test_outbox_relay_keeps_events_until_broker_accepts(db_session: AsyncSession):
    from app.models.outbox import OutboxEvent
    from shared.events import InvoiceFailed
    from shared.outbox import enqueue, publish_pending
    from sqlalchemy.ext.asyncio import async_sessionmaker

    for _ in range(2):
        enqueue(db_session, OutboxEvent, "invoice.failed", InvoiceFailed(
            invoice_id=uuid.uuid4(), cabinet_id=uuid.uuid4(), stage="ocr", reason="x",
            failed_at=datetime.now(timezone.utc)))
    await db_session.commit()
    maker = async_sessionmaker(db_session.bind, expire_on_commit=False)

    async def broker_down(routing_key: str, body: bytes) -> None:
        raise ConnectionError("RabbitMQ indisponible")

    assert await publish_pending(maker, OutboxEvent, broker_down) == 0

    sent = []

    async def broker_up(routing_key: str, body: bytes) -> None:
        sent.append(routing_key)

    assert await publish_pending(maker, OutboxEvent, broker_up) == 2
    assert await publish_pending(maker, OutboxEvent, broker_up) == 0
    assert sent == ["invoice.failed", "invoice.failed"]


@pytest.mark.asyncio
async def test_stuck_invoice_marked_failed_then_retried(
    client: AsyncClient, db_session: AsyncSession, comptable_auth_headers: dict[str, str],
    cabinet_id: uuid.UUID, client_user_id: uuid.UUID,
):
    from datetime import timedelta

    from app.models.outbox import OutboxEvent
    from app.services.recovery import mark_stuck_invoices
    from sqlalchemy import select

    fresh = await _new_facture(db_session, cabinet_id, client_user_id)
    old = await _new_facture(db_session, cabinet_id, client_user_id)
    old.updated_at = datetime.now(timezone.utc) - timedelta(hours=1)
    await db_session.commit()

    assert await mark_stuck_invoices(db_session, older_than_minutes=15) == 1
    await db_session.refresh(old)
    await db_session.refresh(fresh)
    assert old.statut == StatutFacture.ECHEC_EXTRACTION and "15 minutes" in old.motif_echec
    assert fresh.statut == StatutFacture.RECUE

    # Relance : seulement pour une facture en échec
    assert (await client.post(f"/api/factures/{fresh.id}/relancer", headers=comptable_auth_headers)).status_code == 409
    response = await client.post(f"/api/factures/{old.id}/relancer", headers=comptable_auth_headers)
    assert response.status_code == 200
    assert response.json()["statut"] == StatutFacture.RECUE
    assert response.json()["motif_echec"] is None
    events = (await db_session.execute(select(OutboxEvent))).scalars().all()
    assert [e.routing_key for e in events] == ["invoice.uploaded"]


def test_journal_achats_pcgnm_balanced_and_validated_only():
    from datetime import date

    from app.services.export_service import ExportService

    def facture(statut, categorie, ht, ttc):
        return Facture(
            id=uuid.uuid4(), cabinet_id=uuid.uuid4(), client_id=uuid.uuid4(), statut=statut,
            storage_path="x", filename="x", mime_type="image/jpeg", fournisseur="Maroc Telecom",
            numero_facture="F-12", date_facture=date(2026, 12, 1), montant_ht=ht,
            montant_tva=round(ttc - ht, 2), montant_ttc=ttc, devise="MAD", categorie=categorie,
        )

    csv_text = ExportService.export_journal_achats([
        facture(StatutFacture.VALIDEE, "Télécom", 399.0, 478.8),
        facture(StatutFacture.A_VALIDER, None, 100.0, 120.0),
    ])
    rows = [r.split(";") for r in csv_text.strip().splitlines()[1:]]
    assert [r[3] for r in rows] == ["6145", "34552", "4411"]
    assert rows[0][1] == "01/12/2026"
    debit = sum(float(r[5].replace(",", ".")) for r in rows if r[5])
    credit = sum(float(r[6].replace(",", ".")) for r in rows if r[6])
    assert round(debit, 2) == round(credit, 2) == 478.8


# ── Règles métier : verrou, doublons, périmètre comptable ──────────


async def _facture_a_valider(db_session, cabinet_id, client_id, numero="F-001", fournisseur="Maroc Telecom"):
    facture = await _new_facture(db_session, cabinet_id, client_id, statut=StatutFacture.A_VALIDER)
    facture.numero_facture, facture.fournisseur = numero, fournisseur
    facture.montant_ht, facture.montant_tva, facture.montant_ttc = 100.0, 20.0, 120.0
    await db_session.commit()
    return facture


@pytest.mark.asyncio
async def test_validated_invoice_is_locked(
    client: AsyncClient, db_session: AsyncSession, comptable_auth_headers: dict[str, str],
    cabinet_id: uuid.UUID, client_user_id: uuid.UUID,
):
    facture = await _facture_a_valider(db_session, cabinet_id, client_user_id)
    url = f"/api/factures/{facture.id}"
    assert (await client.post(f"{url}/valider", headers=comptable_auth_headers, json={"action": "VALIDER"})).status_code == 200

    assert (await client.put(url, headers=comptable_auth_headers, json={"montant_ttc": 1.0})).status_code == 409
    assert (await client.post(f"{url}/valider", headers=comptable_auth_headers,
                              json={"action": "REJETER", "motif_rejet": "x"})).status_code == 409
    assert (await client.get(url, headers=comptable_auth_headers)).json()["montant_ttc"] == 120.0


@pytest.mark.asyncio
async def test_duplicate_flagged_and_cannot_be_validated_twice(
    client: AsyncClient, db_session: AsyncSession, comptable_auth_headers: dict[str, str],
    cabinet_id: uuid.UUID, client_user_id: uuid.UUID,
):
    first = await _facture_a_valider(db_session, cabinet_id, client_user_id)
    await client.post(f"/api/factures/{first.id}/valider", headers=comptable_auth_headers, json={"action": "VALIDER"})

    second = await _facture_a_valider(db_session, cabinet_id, client_user_id, numero=" f-001 ", fournisseur="MAROC TELECOM")
    corrected = await client.put(f"/api/factures/{second.id}", headers=comptable_auth_headers, json={"categorie": "Télécom"})
    assert corrected.json()["doublon_de"] == str(first.id)

    refused = await client.post(f"/api/factures/{second.id}/valider", headers=comptable_auth_headers, json={"action": "VALIDER"})
    assert refused.status_code == 409 and "Doublon" in refused.json()["detail"]
    # Le rejet reste possible (c'est justement le bon traitement d'un doublon)
    rejected = await client.post(f"/api/factures/{second.id}/valider", headers=comptable_auth_headers,
                                 json={"action": "REJETER", "motif_rejet": "Doublon"})
    assert rejected.status_code == 200


@pytest.mark.asyncio
async def test_comptable_only_sees_own_and_unassigned_clients(
    client: AsyncClient, db_session: AsyncSession, comptable_auth_headers: dict[str, str],
    cabinet_id: uuid.UUID, client_user_id: uuid.UUID, comptable_user_id: uuid.UUID,
):
    from app.events.consumers import handle_client_assigned
    from shared.events import ClientAssigned

    autre_comptable = uuid.uuid4()
    client_a_moi, client_autre, client_libre = client_user_id, uuid.uuid4(), uuid.uuid4()
    now = datetime.now(timezone.utc)
    await handle_client_assigned(ClientAssigned(client_id=client_a_moi, cabinet_id=cabinet_id,
                                                comptable_user_id=comptable_user_id, assigned_at=now), session=db_session)
    await handle_client_assigned(ClientAssigned(client_id=client_autre, cabinet_id=cabinet_id,
                                                comptable_user_id=autre_comptable, assigned_at=now), session=db_session)

    mine = await _new_facture(db_session, cabinet_id, client_a_moi)
    other = await _new_facture(db_session, cabinet_id, client_autre)
    free = await _new_facture(db_session, cabinet_id, client_libre)

    ids = {f["id"] for f in (await client.get("/api/factures", headers=comptable_auth_headers)).json()}
    assert ids == {str(mine.id), str(free.id)}
    assert (await client.get(f"/api/factures/{other.id}", headers=comptable_auth_headers)).status_code == 404

    # L'administrateur du cabinet voit tout
    admin = {"Authorization": f"Bearer {create_test_token(user_id=uuid.uuid4(), cabinet_id=cabinet_id, role=Role.ADMIN_CABINET)}"}
    assert len((await client.get("/api/factures", headers=admin)).json()) == 3


@pytest.mark.asyncio
async def test_retention_purges_only_old_rejected(
    db_session: AsyncSession, cabinet_id: uuid.UUID, client_user_id: uuid.UUID, tmp_path
):
    from datetime import timedelta

    from app.services.retention import purge_rejected
    from sqlalchemy import select

    class FakeStorage:
        deleted: list[str] = []

        async def delete_file(self, path: str) -> None:
            self.deleted.append(path)

    old_rejected = await _new_facture(db_session, cabinet_id, client_user_id, statut=StatutFacture.REJETEE)
    old_validated = await _new_facture(db_session, cabinet_id, client_user_id, statut=StatutFacture.VALIDEE)
    recent_rejected = await _new_facture(db_session, cabinet_id, client_user_id, statut=StatutFacture.REJETEE)
    for f in (old_rejected, old_validated):
        f.updated_at = datetime.now(timezone.utc) - timedelta(days=400)
    await db_session.commit()

    storage = FakeStorage()
    assert await purge_rejected(db_session, storage, jours=180) == 1  # simulation
    assert storage.deleted == []
    assert await purge_rejected(db_session, storage, jours=180, dry_run=False) == 1
    remaining = {f.id for f in (await db_session.execute(select(Facture))).scalars().all()}
    assert remaining == {old_validated.id, recent_rejected.id}


@pytest.mark.asyncio
async def test_list_is_paginated_and_stats_cover_everything(
    client: AsyncClient, db_session: AsyncSession, comptable_auth_headers: dict[str, str],
    cabinet_id: uuid.UUID, client_user_id: uuid.UUID,
):
    for _ in range(5):
        await _new_facture(db_session, cabinet_id, client_user_id)
    validee = await _facture_a_valider(db_session, cabinet_id, client_user_id, numero="V-1")
    validee.statut = StatutFacture.VALIDEE
    await db_session.commit()

    page1 = await client.get("/api/factures", headers=comptable_auth_headers, params={"limit": 4})
    page2 = await client.get("/api/factures", headers=comptable_auth_headers, params={"limit": 4, "offset": 4})
    assert page1.headers["X-Total-Count"] == "6"
    assert len(page1.json()) == 4 and len(page2.json()) == 2
    assert not {f["id"] for f in page1.json()} & {f["id"] for f in page2.json()}
    assert (await client.get("/api/factures", headers=comptable_auth_headers, params={"limit": 1000})).status_code == 422

    stats = (await client.get("/api/factures/stats", headers=comptable_auth_headers)).json()
    assert stats["par_statut"] == {"RECUE": 5, "VALIDEE": 1}
    assert stats["total_ttc_valide"] == 120.0
    assert stats["recues_aujourdhui"] == 6
