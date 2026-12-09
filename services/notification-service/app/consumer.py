"""RabbitMQ consumer for invoice events: broadcasts to WebSockets & sends mobile push."""

from __future__ import annotations

import asyncio
import json

from app.fcm_client import FCMClient
from app.websocket_manager import WebSocketManager
from shared.events import (
    ALL_QUEUES,
    QUEUE_CLIENT_SUSPENDED,
    QUEUE_INVOICE_EXTRACTED,
)
from shared.logging import get_logger

logger = get_logger(__name__)

try:
    import aio_pika  # noqa: F401  (test de disponibilité)
    from shared.broker import connect, declare_bound_queue
    _HAS_AIO_PIKA = True
except ImportError:
    _HAS_AIO_PIKA = False


class NotificationConsumer:
    def __init__(
        self,
        ws_manager: WebSocketManager,
        fcm_client: FCMClient,
    ) -> None:
        self.ws_manager = ws_manager
        self.fcm = fcm_client

    async def handle_event(self, routing_key: str, data: dict) -> None:
        """Route incoming event to WebSocket and/or mobile push."""
        cabinet_id = data.get("cabinet_id")
        if not cabinet_id:
            return

        # 1. Real-time broadcast to cabinet WebSocket subscribers
        await self.ws_manager.broadcast_to_cabinet(cabinet_id, data)

        # 2. Push notifications to mobile client
        if routing_key == QUEUE_INVOICE_EXTRACTED:
            client_id = data.get("client_id") or data.get("invoice_id")
            fournisseur = data.get("fournisseur") or "Fournisseur"
            montant = data.get("montant_ttc")
            ttc_str = f"{montant:.2f} €" if montant else ""

            await self.fcm.send_push_notification(
                user_id=client_id,
                title="Facture analysée",
                body=f"Votre justificatif {fournisseur} {ttc_str} a été extrait.",
                data={"invoice_id": str(data.get("invoice_id"))},
            )

        elif routing_key == QUEUE_CLIENT_SUSPENDED:
            client_id = data.get("client_id")
            if client_id:
                await self.fcm.send_push_notification(
                    user_id=client_id,
                    title="Accès ComptaScan suspendu",
                    body=f"Raison : {data.get('reason') or 'Veuillez contacter votre cabinet.'}",
                )

    async def start(self) -> None:
        if not _HAS_AIO_PIKA:
            logger.warning("aio_pika_not_installed_notification_consumer_idle")
            return

        connection = await connect()
        channel = await connection.channel()

        # Une file dédiée par événement, liée à l'exchange, consommée en parallèle
        # (l'ancienne boucle restait bloquée sur la première file).
        for routing_key in ALL_QUEUES:
            queue = await declare_bound_queue(
                channel, f"notification-service.{routing_key}", routing_key
            )
            await queue.consume(self._make_callback(routing_key))
            logger.info("notification_consumer_listening", queue=routing_key)

        # Garde la tâche vivante tant que le service tourne
        await asyncio.Future()

    def _make_callback(self, routing_key: str):
        async def _on_message(message) -> None:
            async with message.process():
                try:
                    payload = json.loads(message.body)
                    await self.handle_event(routing_key, payload)
                except Exception as exc:
                    logger.error("notification_consumer_error", queue=routing_key, error=str(exc))

        return _on_message
