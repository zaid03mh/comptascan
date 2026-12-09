"""RabbitMQ event publishers for cabinet-service."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel
from shared.events import (
    QUEUE_CLIENT_STATUS_CHANGED,
    QUEUE_CLIENT_SUSPENDED,
    ClientStatusChanged,
    ClientSuspended,
)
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
    """Return a shared RabbitMQ connection or None if disabled/unreachable."""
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


async def publish_client_suspended(
    client_id: uuid.UUID,
    cabinet_id: uuid.UUID,
    reason: str | None = None,
) -> None:
    """Publish a client.suspended event to RabbitMQ."""
    event = ClientSuspended(
        client_id=client_id,
        cabinet_id=cabinet_id,
        reason=reason,
        suspended_at=datetime.now(timezone.utc),
    )

    if not _HAS_AIO_PIKA:
        logger.info("aio_pika_not_installed_event_skipped", event=QUEUE_CLIENT_SUSPENDED, client_id=str(client_id))
        return

    try:
        conn = await get_broker_connection()
        if conn:
            await publish_event(conn, QUEUE_CLIENT_SUSPENDED, event)
            logger.info("event_published", event=QUEUE_CLIENT_SUSPENDED, client_id=str(client_id))
        else:
            logger.warning("rabbitmq_offline_event_skipped", event=QUEUE_CLIENT_SUSPENDED, client_id=str(client_id))
    except Exception as exc:
        logger.error("publish_event_error", event=QUEUE_CLIENT_SUSPENDED, error=str(exc))


async def _publish(routing_key: str, event: BaseModel, client_id: uuid.UUID) -> None:
    if not _HAS_AIO_PIKA:
        logger.info("aio_pika_not_installed_event_skipped", event=routing_key, client_id=str(client_id))
        return
    try:
        conn = await get_broker_connection()
        if conn:
            await publish_event(conn, routing_key, event)
        else:
            logger.warning("rabbitmq_offline_event_skipped", event=routing_key, client_id=str(client_id))
    except Exception as exc:
        logger.error("publish_event_error", event=routing_key, error=str(exc))


async def publish_client_status_changed(
    client_id: uuid.UUID,
    cabinet_id: uuid.UUID,
    statut: str,
    reason: str | None = None,
) -> None:
    """Publish client.status_changed (consommé par auth-service et invoice-service)."""
    event = ClientStatusChanged(
        client_id=client_id,
        cabinet_id=cabinet_id,
        statut=str(statut),
        reason=reason,
        changed_at=datetime.now(timezone.utc),
    )
    await _publish(QUEUE_CLIENT_STATUS_CHANGED, event, client_id)
