"""RabbitMQ event publisher for invoice-service."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from shared.events import QUEUE_INVOICE_UPLOADED, InvoiceUploaded
from shared.logging import get_logger

logger = get_logger(__name__)

try:
    import aio_pika  # noqa: F401  (test de disponibilité)
    from shared.broker import connect, publish_event
    _HAS_AIO_PIKA = True
except ImportError:
    _HAS_AIO_PIKA = False

_connection: Any = None


async def get_broker_connection() -> Any:
    global _connection  # noqa: PLW0603
    if not _HAS_AIO_PIKA:
        return None

    if _connection is not None and not getattr(_connection, "is_closed", False):
        return _connection

    try:
        _connection = await connect()
        return _connection
    except Exception as exc:
        logger.warning("rabbitmq_connection_failed", error=str(exc))
        return None


async def publish_invoice_uploaded(
    invoice_id: uuid.UUID,
    cabinet_id: uuid.UUID,
    client_id: uuid.UUID,
    storage_path: str,
) -> None:
    """Publie l'événement invoice.uploaded sur RabbitMQ."""
    event = InvoiceUploaded(
        invoice_id=invoice_id,
        cabinet_id=cabinet_id,
        client_id=client_id,
        storage_path=storage_path,
        uploaded_at=datetime.now(timezone.utc),
    )

    if not _HAS_AIO_PIKA:
        logger.info("aio_pika_not_installed_event_skipped", event_name=QUEUE_INVOICE_UPLOADED, invoice_id=str(invoice_id))
        return

    try:
        conn = await get_broker_connection()
        if conn:
            await publish_event(conn, QUEUE_INVOICE_UPLOADED, event)
            logger.info("event_published", event_name=QUEUE_INVOICE_UPLOADED, invoice_id=str(invoice_id))
        else:
            logger.warning("rabbitmq_offline_event_skipped", event_name=QUEUE_INVOICE_UPLOADED, invoice_id=str(invoice_id))
    except Exception as exc:
        logger.error("publish_event_error", event_name=QUEUE_INVOICE_UPLOADED, error=str(exc))

