"""RabbitMQ event consumers for invoice-service."""

from __future__ import annotations

import asyncio

import app.core.database as db_module
from app.models.audit_log import AuditLog
from app.models.extraction import Extraction
from app.models.facture import StatutFacture
from app.repositories.facture_repository import FactureRepository
from app.services.risk import evaluer_et_enregistrer
from pydantic import ValidationError
from shared.events import (
    QUEUE_CLIENT_ASSIGNED,
    QUEUE_CLIENT_STATUS_CHANGED,
    QUEUE_INVOICE_EXTRACTED,
    QUEUE_INVOICE_FAILED,
    ClientAssigned,
    ClientStatusChanged,
    InvoiceExtracted,
    InvoiceFailed,
)
from shared.logging import get_logger
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)

try:
    from shared.broker import connect, declare_bound_queue, park_dead_letter

    _HAS_AIO_PIKA = True
except ImportError:
    _HAS_AIO_PIKA = False


_EN_TRAITEMENT_OU_ECHEC = (
    StatutFacture.RECUE,
    StatutFacture.OCR_EN_COURS,
    StatutFacture.ECHEC_EXTRACTION,
)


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
    # Une extraction tardive n'écrase jamais le travail du comptable (correction, validation)
    if facture.statut not in (*_EN_TRAITEMENT_OU_ECHEC,):
        logger.info("extraction_ignored_already_handled", invoice_id=str(facture.id), statut=facture.statut)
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
    facture.motif_echec = (
        "Aucune donnée exploitable n'a pu être lue sur la pièce : saisie manuelle nécessaire."
        if nothing_extracted
        else None
    )

    doublon = await repo.find_duplicate(facture)
    facture.doublon_de = doublon.id if doublon else None
    # Score de risque : la file de validation est triée par risque décroissant
    await evaluer_et_enregistrer(session, facture, confiance=event.confidence_score, methode=event.methode)
    await repo.update(facture)

    # Historique de l'extraction (score de confiance et texte lu affichés côté web)
    await repo.add_extraction(
        Extraction(
            cabinet_id=facture.cabinet_id,
            facture_id=facture.id,
            raw_text=event.raw_text or "",
            confidence_score=event.confidence_score,
            # Le texte OCR est déjà dans raw_text : on ne le duplique pas dans le JSON
            donnees_extraites=event.model_dump(mode="json", exclude={"raw_text"}),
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


# Une facture n'est mise en échec que si elle était encore en traitement automatique :
# un comptable qui l'a déjà corrigée ou validée garde la main.
_EN_TRAITEMENT = (StatutFacture.RECUE, StatutFacture.OCR_EN_COURS)


async def handle_invoice_failed(event: InvoiceFailed, session: AsyncSession | None = None) -> None:
    """Rend visible l'échec du pipeline : statut ECHEC_EXTRACTION, motif et trace d'audit."""
    if session is not None:
        await _apply_failure(session, event)
    else:
        async with db_module.async_session_maker() as new_session:
            await _apply_failure(new_session, event)


async def _apply_failure(session: AsyncSession, event: InvoiceFailed) -> None:
    repo = FactureRepository(session)
    facture = await repo.get_by_id_and_cabinet(event.invoice_id, event.cabinet_id)
    if not facture:
        logger.warning("facture_not_found_for_failure", invoice_id=str(event.invoice_id))
        return
    if facture.statut not in _EN_TRAITEMENT:
        logger.info("failure_ignored_already_handled", invoice_id=str(facture.id), statut=facture.statut)
        return

    etape = "lecture (OCR)" if event.stage == "ocr" else "extraction des données"
    facture.statut = StatutFacture.ECHEC_EXTRACTION
    facture.motif_echec = f"Échec de l'{etape} : {event.reason}"[:1000]
    await repo.update(facture)
    await repo.add_audit_log(
        AuditLog(
            cabinet_id=facture.cabinet_id,
            facture_id=facture.id,
            user_id=None,
            action="ECHEC_TRAITEMENT",
            details=facture.motif_echec,
        )
    )
    logger.warning("invoice_marked_failed", invoice_id=str(facture.id), stage=event.stage)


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


async def handle_client_assigned(event: ClientAssigned, session: AsyncSession | None = None) -> None:
    """Met à jour le comptable affecté au client (périmètre de visibilité des factures)."""
    if session is not None:
        await FactureRepository(session).set_client_comptable(
            event.client_id, event.cabinet_id, event.comptable_user_id
        )
    else:
        async with db_module.async_session_maker() as new_session:
            await FactureRepository(new_session).set_client_comptable(
                event.client_id, event.cabinet_id, event.comptable_user_id
            )
    logger.info("client_assignment_updated", client_id=str(event.client_id))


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
                await park_dead_letter(connection, f"invoice-service.{QUEUE_INVOICE_EXTRACTED}", message.body, str(err))
            except Exception as exc:
                logger.error("invoice_extracted_processing_error", error=str(exc))
                await park_dead_letter(connection, f"invoice-service.{QUEUE_INVOICE_EXTRACTED}", message.body, str(exc))

    async def _on_failed(message) -> None:
        async with message.process():
            try:
                await handle_invoice_failed(InvoiceFailed.model_validate_json(message.body))
            except Exception as exc:
                logger.error("invoice_failed_processing_error", error=str(exc))
                await park_dead_letter(connection, f"invoice-service.{QUEUE_INVOICE_FAILED}", message.body, str(exc))

    async def _on_status(message) -> None:
        async with message.process():
            try:
                await handle_client_status_changed(ClientStatusChanged.model_validate_json(message.body))
            except ValidationError as err:
                logger.error("invalid_message_payload", error=str(err))
            except Exception as exc:
                logger.error("client_status_processing_error", error=str(exc))
                await park_dead_letter(connection, f"invoice-service.{QUEUE_CLIENT_STATUS_CHANGED}", message.body, str(exc))

    async def _on_assigned(message) -> None:
        async with message.process():
            try:
                await handle_client_assigned(ClientAssigned.model_validate_json(message.body))
            except Exception as exc:
                logger.error("client_assigned_processing_error", error=str(exc))
                await park_dead_letter(connection, f"invoice-service.{QUEUE_CLIENT_ASSIGNED}", message.body, str(exc))

    for routing_key, callback in (
        (QUEUE_INVOICE_EXTRACTED, _on_extracted),
        (QUEUE_CLIENT_STATUS_CHANGED, _on_status),
        (QUEUE_INVOICE_FAILED, _on_failed),
        (QUEUE_CLIENT_ASSIGNED, _on_assigned),
    ):
        queue = await declare_bound_queue(channel, f"invoice-service.{routing_key}", routing_key)
        await queue.consume(callback)
        logger.info("invoice_consumer_listening", queue=routing_key)

    await asyncio.Future()
