"""RabbitMQ event consumers for invoice-service."""

from __future__ import annotations

import asyncio

import app.core.database as db_module
from app.models.extraction import Extraction
from app.models.facture import StatutFacture
from app.repositories.facture_repository import FactureRepository
from pydantic import ValidationError
from shared.events import (
    QUEUE_CLIENT_STATUS_CHANGED,
    QUEUE_INVOICE_EXTRACTED,
    ClientStatusChanged,
    InvoiceExtracted,
)
from shared.logging import get_logger
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)

try:
    from shared.broker import connect, declare_bound_queue

    _HAS_AIO_PIKA = True
except ImportError:
    _HAS_AIO_PIKA = False


async def handle_invoice_extracted(
    event: InvoiceExtracted,
    session: AsyncSession | None = None,
) -> None:
    """Met à jour la facture avec les données extraites par l'OCR + LLM."""
    if session is not None:
        await _apply_extraction(session, event)
    else:
        async with db_module.async_session_maker() as new_session:
            await _apply_extraction(new_session, event)


async def _apply_extraction(session: AsyncSession, event: InvoiceExtracted) -> None:
    repo = FactureRepository(session)
    facture = await repo.get_by_id_and_cabinet(event.invoice_id, event.cabinet_id)
    if not facture:
        logger.warning("facture_not_found_for_extraction", invoice_id=str(event.invoice_id))
        return

    facture.fournisseur = event.fournisseur or facture.fournisseur
    facture.numero_facture = event.numero or facture.numero_facture
    if event.date_facture:
        facture.date_facture = event.date_facture.date()
    facture.montant_ht = event.montant_ht
    facture.montant_tva = event.montant_tva
    facture.montant_ttc = event.montant_ttc
    facture.devise = event.devise
    # Rien d'exploitable (OCR vide, LLM sans résultat) : la pièce est à saisir manuellement
    nothing_extracted = (
        event.montant_ttc is None and event.montant_ht is None and not event.fournisseur
    )
    facture.statut = StatutFacture.ECHEC_EXTRACTION if nothing_extracted else StatutFacture.A_VALIDER

    await repo.update(facture)

    # Historique de l'extraction (score de confiance affiché côté web)
    await repo.add_extraction(
        Extraction(
            cabinet_id=facture.cabinet_id,
            facture_id=facture.id,
            raw_text="",
            confidence_score=event.confidence_score,
            donnees_extraites=event.model_dump(mode="json"),
        )
    )

    if event.lignes:
        await repo.replace_lignes(
            facture_id=facture.id,
            cabinet_id=facture.cabinet_id,
            lignes_data=event.lignes,
        )

    logger.info(
        "invoice_extracted_applied",
        invoice_id=str(facture.id),
        statut=facture.statut,
    )


async def handle_client_status_changed(
    event: ClientStatusChanged,
    session: AsyncSession | None = None,
) -> None:
    """Met à jour la projection locale du statut d'accès du client."""
    if session is not None:
        await FactureRepository(session).set_client_access(event.client_id, event.cabinet_id, event.statut)
    else:
        async with db_module.async_session_maker() as new_session:
            await FactureRepository(new_session).set_client_access(
                event.client_id, event.cabinet_id, event.statut
            )
    logger.info("client_access_updated", client_id=str(event.client_id), statut=event.statut)


async def start_extracted_consumer() -> None:
    """Écoute invoice.extracted et client.status_changed (tâche de fond du service)."""
    if not _HAS_AIO_PIKA:
        logger.warning("aio_pika_not_installed_invoice_consumer_idle")
        return

    try:
        connection = await connect()
    except Exception as exc:
        logger.warning("rabbitmq_unavailable_invoice_consumer_idle", error=str(exc))
        return

    channel = await connection.channel()

    async def _on_extracted(message) -> None:
        async with message.process():
            try:
                await handle_invoice_extracted(InvoiceExtracted.model_validate_json(message.body))
            except ValidationError as err:
                logger.error("invalid_message_payload", error=str(err))
            except Exception as exc:
                logger.error("invoice_extracted_processing_error", error=str(exc))

    async def _on_status(message) -> None:
        async with message.process():
            try:
                await handle_client_status_changed(ClientStatusChanged.model_validate_json(message.body))
            except ValidationError as err:
                logger.error("invalid_message_payload", error=str(err))
            except Exception as exc:
                logger.error("client_status_processing_error", error=str(exc))

    for routing_key, callback in (
        (QUEUE_INVOICE_EXTRACTED, _on_extracted),
        (QUEUE_CLIENT_STATUS_CHANGED, _on_status),
    ):
        queue = await declare_bound_queue(channel, f"invoice-service.{routing_key}", routing_key)
        await queue.consume(callback)
        logger.info("invoice_consumer_listening", queue=routing_key)

    await asyncio.Future()
