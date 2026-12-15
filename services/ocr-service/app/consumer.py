"""RabbitMQ consumer: consumes invoice.uploaded, runs OCR, publishes invoice.ocr_done."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.ocr_engine import OCREngine
from app.preprocessing import preprocess_image
from app.storage import StorageReader
from pydantic import ValidationError
from shared.events import (
    QUEUE_INVOICE_FAILED,
    InvoiceFailed,
    QUEUE_INVOICE_OCR_DONE,
    QUEUE_INVOICE_UPLOADED,
    InvoiceOcrDone,
    InvoiceUploaded,
)
from shared.logging import get_logger

logger = get_logger(__name__)

try:
    import aio_pika  # noqa: F401  (test de disponibilité)
    from shared.broker import connect, declare_bound_queue, park_dead_letter, publish_event
    _HAS_AIO_PIKA = True
except ImportError:
    _HAS_AIO_PIKA = False


class OcrConsumer:
    def __init__(self) -> None:
        self.storage = StorageReader()
        self.ocr_engine = OCREngine()

    async def process_message(
        self,
        event: InvoiceUploaded,
        connection: Any = None,
    ) -> InvoiceOcrDone:
        """Process a single InvoiceUploaded event end-to-end."""
        logger.info(
            "ocr_processing_started",
            invoice_id=str(event.invoice_id),
            cabinet_id=str(event.cabinet_id),
            storage_path=event.storage_path,
        )

        # 1. Download image
        image_bytes = await self.storage.get_image_bytes(event.storage_path)

        # 2. Preprocess with OpenCV
        processed_img = preprocess_image(image_bytes)

        # 3. OCR text extraction
        raw_text, confidence = self.ocr_engine.extract_text(processed_img)

        # 4. Create outcome event
        ocr_done_event = InvoiceOcrDone(
            invoice_id=event.invoice_id,
            cabinet_id=event.cabinet_id,
            raw_text=raw_text,
            confidence=confidence,
            processed_at=datetime.now(timezone.utc),
        )

        logger.info(
            "ocr_processing_completed",
            invoice_id=str(event.invoice_id),
            confidence=confidence,
            chars=len(raw_text),
        )

        # 5. Publish to RabbitMQ if connection provided and aio_pika installed
        if connection and _HAS_AIO_PIKA:
            await publish_event(connection, QUEUE_INVOICE_OCR_DONE, ocr_done_event)
            logger.info("event_published", event_name=QUEUE_INVOICE_OCR_DONE, invoice_id=str(event.invoice_id))

        return ocr_done_event

    async def start(self) -> None:
        """Connect to RabbitMQ and start listening for invoice.uploaded."""
        if not _HAS_AIO_PIKA:
            logger.warning("aio_pika_not_installed_worker_idle")
            return

        connection = await connect()
        channel = await connection.channel()
        queue = await declare_bound_queue(channel, f"ocr-service.{QUEUE_INVOICE_UPLOADED}", QUEUE_INVOICE_UPLOADED)

        logger.info("ocr_consumer_listening", queue=QUEUE_INVOICE_UPLOADED)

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
        queue_name = f"ocr-service.{QUEUE_INVOICE_UPLOADED}"
        try:
            event = InvoiceUploaded.model_validate_json(body)
        except ValidationError as err:
            logger.error("invalid_message_payload", error=str(err))
            if connection and _HAS_AIO_PIKA:
                await park_dead_letter(connection, queue_name, body, f"payload invalide : {err}")
            return

        try:
            await self.process_message(event, connection=connection)
        except Exception as exc:
            reason = f"{type(exc).__name__}: {exc}"
            logger.error("ocr_processing_error", invoice_id=str(event.invoice_id), error=reason)
            if connection and _HAS_AIO_PIKA:
                failed = InvoiceFailed(
                    invoice_id=event.invoice_id,
                    cabinet_id=event.cabinet_id,
                    stage="ocr",
                    reason=reason[:500],
                    failed_at=datetime.now(timezone.utc),
                )
                await publish_event(connection, QUEUE_INVOICE_FAILED, failed)
                await park_dead_letter(connection, queue_name, body, reason)
