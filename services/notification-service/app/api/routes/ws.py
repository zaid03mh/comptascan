"""WebSocket route for real-time cabinet dashboard updates.

Authentification : le jeton n'est plus passé dans l'URL (il finirait dans les logs d'accès
de Traefik et de nginx). Le client ouvre ``/ws`` puis envoie, en premier message :
``{"type": "auth", "token": "<access token>"}``. Le serveur répond ``{"type": "auth_ok"}``
ou ferme la connexion (code 1008).
"""

from __future__ import annotations

import asyncio
import json

from app.api.deps import get_ws_manager
from app.websocket_manager import WebSocketManager
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from shared.logging import get_logger
from shared.security import Role, TokenPayload, _decode_token

logger = get_logger(__name__)
router = APIRouter(tags=["websocket"])

AUTH_TIMEOUT_SECONDS = 10.0
# Le flux temps réel diffuse les événements de tout le cabinet : réservé aux collaborateurs
_ALLOWED_ROLES = {Role.ADMIN_CABINET, Role.COMPTABLE}


async def _authenticate(websocket: WebSocket) -> TokenPayload | None:
    try:
        raw = await asyncio.wait_for(websocket.receive_text(), timeout=AUTH_TIMEOUT_SECONDS)
        message = json.loads(raw)
        if not isinstance(message, dict) or message.get("type") != "auth":
            return None
        payload = _decode_token(str(message.get("token", "")))
    except (asyncio.TimeoutError, json.JSONDecodeError, HTTPException):
        return None
    if payload.role not in _ALLOWED_ROLES:
        return None
    return payload


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    ws_manager: WebSocketManager = Depends(get_ws_manager),
) -> None:
    await websocket.accept()

    try:
        payload = await _authenticate(websocket)
    except WebSocketDisconnect:
        return
    if payload is None:
        logger.warning("ws_auth_failed")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    cabinet_id = payload.cabinet_id
    ws_manager.register(websocket, cabinet_id)
    await websocket.send_text(json.dumps({"type": "auth_ok"}))
    try:
        while True:
            # Attend d'éventuels messages ou pings du client web
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, cabinet_id)
    except Exception as exc:
        logger.error("ws_error", error=str(exc))
        ws_manager.disconnect(websocket, cabinet_id)
