"""RabbitMQ consumer: consumes invoice.ocr_done, calls LLM, publishes invoice.extracted."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.llm_client import LLMExtractor
from pydantic import ValidationError
from shared.events import (
    QUEUE_INVOICE_FAILED,
    InvoiceFailed,
    QUEUE_INVOICE_EXTRACTED,
    QUEUE_INVOICE_OCR_DONE,
    InvoiceExtracted,
    InvoiceOcrDone,
)
from shared.logging import get_logger

logger = get_logger(__name__)

try:
    import aio_pika  # noqa: F401  (test de disponibilité)
    from shared.broker import connect, declare_bound_queue, park_dead_letter, publish_event
    _HAS_AIO_PIKA = True
except ImportError:
    _HAS_AIO_PIKA = False


class ExtractionConsumer:
    def __init__(self) -> None:
        self.extractor = LLMExtractor()

    async def process_message(
        self,
        event: InvoiceOcrDone,
        connection: Any = None,
    ) -> InvoiceExtracted:
        """Process a single InvoiceOcrDone event and publish InvoiceExtracted."""
        logger.info(
            "extraction_processing_started",
            invoice_id=str(event.invoice_id),
            cabinet_id=str(event.cabinet_id),
        )

        extracted = await self.extractor.extract_from_text(
            raw_text=event.raw_text,
            ocr_confidence=event.confidence,
        )

        date_parsed = None
        if extracted.date_facture:
            try:
                date_parsed = datetime.fromisoformat(extracted.date_facture)
            except ValueError:
                pass

        invoice_extracted_event = InvoiceExtracted(
            invoice_id=event.invoice_id,
            cabinet_id=event.cabinet_id,
            fournisseur=extracted.fournisseur,
            numero=extracted.numero,
            date_facture=date_parsed,
            montant_ht=extracted.montant_ht,
            montant_tva=extracted.montant_tva,
            montant_ttc=extracted.montant_ttc,
            devise=extracted.devise,
            lignes=[ligne.model_dump() for ligne in extracted.lignes],
            confidence_score=extracted.confidence_score,
            methode=extracted.methode,
            # Le texte OCR est conservé (tronqué) pour que le comptable vérifie la lecture
            raw_text=(event.raw_text or "")[:20000],
            ocr_confidence=event.confidence,
            extracted_at=datetime.now(timezone.utc),
        )

        logger.info(
            "extraction_processing_completed",
            invoice_id=str(event.invoice_id),
            fournisseur=invoice_extracted_event.fournisseur,
            montant_ttc=invoice_extracted_event.montant_ttc,
            confidence_score=invoice_extracted_event.confidence_score,
        )

        if connection and _HAS_AIO_PIKA:
            await publish_event(connection, QUEUE_INVOICE_EXTRACTED, invoice_extracted_event)
            logger.info("event_published", event_name=QUEUE_INVOICE_EXTRACTED, invoice_id=str(event.invoice_id))

        return invoice_extracted_event

    async def start(self) -> None:
        """Connect to RabbitMQ and start listening for invoice.ocr_done."""
        if not _HAS_AIO_PIKA:
            logger.warning("aio_pika_not_installed_worker_idle")
            return

        connection = await connect()
        channel = await connection.channel()
        queue = await declare_bound_queue(channel, f"extraction-service.{QUEUE_INVOICE_OCR_DONE}", QUEUE_INVOICE_OCR_DONE)

        logger.info("extraction_consumer_listening", queue=QUEUE_INVOICE_OCR_DONE)

        async with queue.iterator() as queue_iter:
            async for message in queue_iter:
                async with message.process():
                    await self.handle_raw(message.body, connection)

    async def handle_raw(self, body: bytes, connection: Any = None) -> None:
        """Traite un message brut ; un échec n'est jamais silencieux.

        - message illisible : rangé dans la file des messages en échec ;
        - erreur de traitement : la facture passe en échec (invoice.failed) pour que le
          comptable la voie, et le message est conservé pour être rejoué.
        """
        queue_name = f"extraction-service.{QUEUE_INVOICE_OCR_DONE}"
        try:
            event = InvoiceOcrDone.model_validate_json(body)
        except ValidationError as err:
            logger.error("invalid_message_payload", error=str(err))
            if connection and _HAS_AIO_PIKA:
                await park_dead_letter(connection, queue_name, body, f"payload invalide : {err}")
            return

        try:
            await self.process_message(event, connection=connection)
        except Exception as exc:
            reason = f"{type(exc).__name__}: {exc}"
            logger.error("extraction_processing_error", invoice_id=str(event.invoice_id), error=reason)
            if connection and _HAS_AIO_PIKA:
                failed = InvoiceFailed(
                    invoice_id=event.invoice_id,
                    cabinet_id=event.cabinet_id,
                    stage="extraction",
                    reason=reason[:500],
                    failed_at=datetime.now(timezone.utc),
                )
                await publish_event(connection, QUEUE_INVOICE_FAILED, failed)
                await park_dead_letter(connection, queue_name, body, reason)
