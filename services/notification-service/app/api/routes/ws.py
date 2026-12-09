"""WebSocket route for real-time cabinet dashboard updates."""

from __future__ import annotations

from app.api.deps import get_ws_manager
from app.websocket_manager import WebSocketManager
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from jose import JWTError
from shared.logging import get_logger
from shared.security import _decode_token

logger = get_logger(__name__)
router = APIRouter(tags=["websocket"])


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str | None = Query(None),
    ws_manager: WebSocketManager = Depends(get_ws_manager),
) -> None:
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        payload = _decode_token(token)
        cabinet_id = payload.cabinet_id
    except (JWTError, Exception) as exc:
        logger.warning("ws_auth_failed", error=str(exc))
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await ws_manager.connect(websocket, cabinet_id)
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

