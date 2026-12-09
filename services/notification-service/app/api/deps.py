"""Dependencies for notification-service."""

from __future__ import annotations

from typing import Annotated

from app.fcm_client import FCMClient
from app.websocket_manager import WebSocketManager
from fastapi import Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from shared.security import TokenPayload, _decode_token

_ws_manager = WebSocketManager()
_fcm_client = FCMClient()
_bearer_scheme = HTTPBearer(auto_error=False)


def get_ws_manager() -> WebSocketManager:
    return _ws_manager


def get_fcm_client() -> FCMClient:
    return _fcm_client


async def get_current_user_from_token(
    token: str | None = Query(None),
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> TokenPayload:
    """Authentifie l'utilisateur soit via le header Bearer, soit via le query param token (idéal WebSocket)."""
    raw_token = None
    if credentials:
        raw_token = credentials.credentials
    elif token:
        raw_token = token

    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token d'authentification manquant",
        )

    return _decode_token(raw_token)


CurrentUser = Annotated[TokenPayload, Depends(get_current_user_from_token)]

