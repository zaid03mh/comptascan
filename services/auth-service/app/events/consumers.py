"""RabbitMQ consumer for auth-service: applies client access status changes to user accounts."""

from __future__ import annotations

import asyncio

import app.core.database as db_module
from app.models.user import StatutCompte
from app.repositories.token_repository import TokenRepository
from app.repositories.user_repository import UserRepository
from pydantic import ValidationError
from shared.events import QUEUE_CLIENT_STATUS_CHANGED, ClientStatusChanged
from shared.logging import get_logger
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)

try:
    from shared.broker import connect, declare_bound_queue

    _HAS_AIO_PIKA = True
except ImportError:
    _HAS_AIO_PIKA = False


async def handle_client_status_changed(
    event: ClientStatusChanged,
    session: AsyncSession | None = None,
) -> None:
    """Le dossier client porte l'id du compte utilisateur CLIENT (cf. POST /api/auth/invite)."""
    if session is not None:
        await _apply(session, event)
        return
    async with db_module.async_session_maker() as new_session:
        await _apply(new_session, event)


async def _apply(session: AsyncSession, event: ClientStatusChanged) -> None:
    user_repo = UserRepository(session)
    user = await user_repo.get_by_id(event.client_id)
    if user is None or str(user.cabinet_id) != str(event.cabinet_id):
        logger.warning("client_status_user_not_found", client_id=str(event.client_id))
        return

    try:
        new_status = StatutCompte(event.statut)
    except ValueError:
        logger.error("client_status_unknown", statut=event.statut)
        return

    user.statut = new_status
    await user_repo.update(user)

    # Un compte suspendu ou révoqué perd immédiatement ses sessions (plus de refresh possible)
    if new_status != StatutCompte.ACTIF:
        await TokenRepository(session).revoke_all_for_user(user.id)

    logger.info("client_status_applied", user_id=str(user.id), statut=new_status)


async def start_status_consumer() -> None:
    """Tâche de fond : écoute client.status_changed."""
    if not _HAS_AIO_PIKA:
        logger.warning("aio_pika_not_installed_auth_consumer_idle")
        return
    try:
        connection = await connect()
    except Exception as exc:
        logger.warning("rabbitmq_unavailable_auth_consumer_idle", error=str(exc))
        return

    channel = await connection.channel()
    queue = await declare_bound_queue(
        channel, f"auth-service.{QUEUE_CLIENT_STATUS_CHANGED}", QUEUE_CLIENT_STATUS_CHANGED
    )

    async def _on_message(message) -> None:
        async with message.process():
            try:
                await handle_client_status_changed(ClientStatusChanged.model_validate_json(message.body))
            except ValidationError as err:
                logger.error("invalid_message_payload", error=str(err))
            except Exception as exc:
                logger.error("client_status_processing_error", error=str(exc))

    await queue.consume(_on_message)
    logger.info("auth_consumer_listening", queue=QUEUE_CLIENT_STATUS_CHANGED)
    await asyncio.Future()
