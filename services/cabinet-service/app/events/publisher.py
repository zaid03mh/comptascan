"""Événements publiés par cabinet-service, via l'outbox transactionnelle (cf. shared.outbox).

Les événements sont ajoutés à la transaction de la donnée métier : une suspension enregistrée
est forcément propagée à auth-service et invoice-service, même si RabbitMQ est indisponible.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.models.outbox import OutboxEvent
from shared.events import (
    QUEUE_CLIENT_ASSIGNED,
    QUEUE_CLIENT_STATUS_CHANGED,
    QUEUE_CLIENT_SUSPENDED,
    ClientAssigned,
    ClientStatusChanged,
    ClientSuspended,
)
from shared.outbox import enqueue
from sqlalchemy.ext.asyncio import AsyncSession


def enqueue_client_suspended(
    session: AsyncSession,
    client_id: uuid.UUID,
    cabinet_id: uuid.UUID,
    reason: str | None = None,
) -> None:
    """client.suspended : notification push au client."""
    event = ClientSuspended(
        client_id=client_id,
        cabinet_id=cabinet_id,
        reason=reason,
        suspended_at=datetime.now(timezone.utc),
    )
    enqueue(session, OutboxEvent, QUEUE_CLIENT_SUSPENDED, event)


def enqueue_client_status_changed(
    session: AsyncSession,
    client_id: uuid.UUID,
    cabinet_id: uuid.UUID,
    statut: str,
    reason: str | None = None,
) -> None:
    """client.status_changed (consommé par auth-service et invoice-service)."""
    event = ClientStatusChanged(
        client_id=client_id,
        cabinet_id=cabinet_id,
        statut=str(statut),
        reason=reason,
        changed_at=datetime.now(timezone.utc),
    )
    enqueue(session, OutboxEvent, QUEUE_CLIENT_STATUS_CHANGED, event)


def enqueue_client_assigned(
    session: AsyncSession,
    client_id: uuid.UUID,
    cabinet_id: uuid.UUID,
    comptable_user_id: uuid.UUID | None,
) -> None:
    """client.assigned (consommé par invoice-service : périmètre de visibilité des factures)."""
    event = ClientAssigned(
        client_id=client_id,
        cabinet_id=cabinet_id,
        comptable_user_id=comptable_user_id,
        assigned_at=datetime.now(timezone.utc),
    )
    enqueue(session, OutboxEvent, QUEUE_CLIENT_ASSIGNED, event)
