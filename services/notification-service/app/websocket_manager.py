"""WebSocket connection manager for real-time dashboard updates with Redis pub/sub."""

from __future__ import annotations

import json
import uuid
from typing import Dict, List, Set

from app.config import settings
from fastapi import WebSocket
from shared.logging import get_logger

logger = get_logger(__name__)

try:
    import redis.asyncio as aioredis
    _HAS_REDIS = True
except ImportError:
    _HAS_REDIS = False


class WebSocketManager:
    def __init__(self) -> None:
        # Local active connections: cabinet_id -> set of WebSocket instances
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self.redis_client = None

    async def connect_redis(self) -> None:
        if not _HAS_REDIS:
            return
        try:
            self.redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
            await self.redis_client.ping()
            logger.info("redis_connected_for_notifications")
        except Exception as exc:
            logger.warning("redis_connection_failed_using_in_memory", error=str(exc))
            self.redis_client = None

    def register(self, websocket: WebSocket, cabinet_id: str) -> None:
        """Ajoute une connexion déjà acceptée et authentifiée au groupe de son cabinet."""
        if cabinet_id not in self.active_connections:
            self.active_connections[cabinet_id] = set()
        self.active_connections[cabinet_id].add(websocket)
        logger.info("websocket_connected", cabinet_id=cabinet_id, total=len(self.active_connections[cabinet_id]))

    def disconnect(self, websocket: WebSocket, cabinet_id: str) -> None:
        if cabinet_id in self.active_connections:
            self.active_connections[cabinet_id].discard(websocket)
            if not self.active_connections[cabinet_id]:
                del self.active_connections[cabinet_id]
        logger.info("websocket_disconnected", cabinet_id=cabinet_id)

    async def broadcast_to_cabinet(self, cabinet_id: str | uuid.UUID, data: dict) -> None:
        """Broadcast JSON payload to all active WebSockets connected to this cabinet."""
        cab_str = str(cabinet_id)
        message_str = json.dumps(data, default=str)

        # 1. Publish to Redis if connected
        if self.redis_client:
            try:
                await self.redis_client.publish(f"cabinet:{cab_str}", message_str)
            except Exception as exc:
                logger.warning("redis_publish_failed", error=str(exc))

        # 2. Local broadcast
        connections = self.active_connections.get(cab_str, set())
        dead_sockets: List[WebSocket] = []

        for ws in list(connections):
            try:
                await ws.send_text(message_str)
            except Exception:
                dead_sockets.append(ws)

        for dead in dead_sockets:
            self.disconnect(dead, cab_str)

        logger.info(
            "websocket_broadcast",
            cabinet_id=cab_str,
            recipients=len(connections) - len(dead_sockets),
            event=data.get("event"),
        )

