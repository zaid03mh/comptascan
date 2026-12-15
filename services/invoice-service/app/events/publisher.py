"""Événements publiés par invoice-service, via l'outbox transactionnelle (cf. shared.outbox)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.models.outbox import OutboxEvent
from shared.events import QUEUE_INVOICE_UPLOADED, InvoiceUploaded
from shared.outbox import enqueue
from sqlalchemy.ext.asyncio import AsyncSession


def enqueue_invoice_uploaded(
    session: AsyncSession,
    invoice_id: uuid.UUID,
    cabinet_id: uuid.UUID,
    client_id: uuid.UUID,
    storage_path: str,
) -> None:
    """Programme invoice.uploaded : publié par le relais une fois la transaction validée."""
    event = InvoiceUploaded(
        invoice_id=invoice_id,
        cabinet_id=cabinet_id,
        client_id=client_id,
        storage_path=storage_path,
        uploaded_at=datetime.now(timezone.utc),
    )
    enqueue(session, OutboxEvent, QUEUE_INVOICE_UPLOADED, event)
