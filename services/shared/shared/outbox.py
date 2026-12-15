"""Transactional outbox : un événement n'est jamais perdu entre la base et RabbitMQ.

Principe :
1. le service écrit l'événement dans la table ``outbox_events`` **dans la même transaction**
   que la donnée métier (``enqueue``) : soit les deux sont enregistrés, soit aucun ;
2. une tâche de fond (``relay_forever``) publie les événements en attente et les marque
   publiés. Si RabbitMQ est indisponible, elle réessaie plus tard : rien n'est perdu.

La livraison est « au moins une fois » : les consommateurs doivent être idempotents
(c'est le cas : ils appliquent un état, et ignorent les factures déjà traitées).
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from pydantic import BaseModel
from sqlalchemy import DateTime, Integer, String, Text, Uuid, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column

from .logging import get_logger

logger = get_logger(__name__)

BATCH_SIZE = 50


def outbox_model(base: Any) -> type:
    """Crée le modèle ``outbox_events`` sur la base déclarative du service."""

    class OutboxEvent(base):
        __tablename__ = "outbox_events"

        id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
        routing_key: Mapped[str] = mapped_column(String(100), nullable=False)
        payload: Mapped[str] = mapped_column(Text, nullable=False)
        created_at: Mapped[datetime] = mapped_column(
            DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
        )
        published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
        attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
        last_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    return OutboxEvent


def enqueue(session: AsyncSession, model: type, routing_key: str, event: BaseModel) -> None:
    """Ajoute l'événement à la transaction en cours (publié après le commit par le relais)."""
    session.add(model(routing_key=routing_key, payload=event.model_dump_json()))


Publisher = Callable[[str, bytes], Awaitable[None]]


async def publish_pending(session_maker: async_sessionmaker, model: type, publish: Publisher) -> int:
    """Publie un lot d'événements en attente, dans l'ordre. Renvoie le nombre publié."""
    published = 0
    async with session_maker() as session:
        rows = (
            await session.execute(
                select(model)
                .where(model.published_at.is_(None))
                .order_by(model.created_at)
                .limit(BATCH_SIZE)
                .with_for_update(skip_locked=True)
            )
        ).scalars().all()
        for row in rows:
            try:
                await publish(row.routing_key, row.payload.encode())
            except Exception as exc:
                row.attempts += 1
                row.last_error = str(exc)[:500]
                # On s'arrête pour garder l'ordre des événements ; nouvel essai au prochain tour
                break
            row.published_at = datetime.now(timezone.utc)
            row.attempts += 1
            published += 1
        await session.commit()
    return published


async def relay_forever(
    session_maker: async_sessionmaker,
    model: type,
    interval: float = 2.0,
    on_tick: Callable[[], Awaitable[None]] | None = None,
) -> None:
    """Tâche de fond du service : publie l'outbox en continu (et lance ``on_tick``)."""
    try:
        from aio_pika import DeliveryMode, Message

        from .broker import _get_exchange, connect
    except ImportError:
        logger.warning("aio_pika_not_installed_outbox_idle")
        return

    connection = None

    async def publish(routing_key: str, body: bytes) -> None:
        nonlocal connection
        if connection is None or connection.is_closed:
            connection = await connect()
        async with connection.channel() as channel:
            exchange = await _get_exchange(channel)
            await exchange.publish(
                Message(body=body, delivery_mode=DeliveryMode.PERSISTENT, content_type="application/json"),
                routing_key=routing_key,
            )

    logger.info("outbox_relay_started")
    while True:
        try:
            count = await publish_pending(session_maker, model, publish)
            if count:
                logger.info("outbox_published", count=count)
            if on_tick is not None:
                await on_tick()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("outbox_relay_error", error=str(exc))
            connection = None
        await asyncio.sleep(interval)
