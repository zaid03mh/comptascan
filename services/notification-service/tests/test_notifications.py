"""Unit and integration tests for notification-service (devices, FCM, WebSockets, consumer)."""

from __future__ import annotations

import json
import uuid
import pytest
from httpx import AsyncClient
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from conftest import create_test_token

from app.api.deps import _fcm_client, _ws_manager
from app.consumer import NotificationConsumer
from app.main import app
from shared.events import QUEUE_INVOICE_EXTRACTED
from shared.security import Role


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "notification-service"}


@pytest.mark.asyncio
async def test_register_device_token(client: AsyncClient, auth_headers: dict[str, str], user_id: uuid.UUID):
    fcm_token = "fcm_test_device_token_xyz_123456789"
    response = await client.post(
        "/api/notifications/devices",
        headers=auth_headers,
        json={"token": fcm_token, "platform": "android"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "registered"
    assert response.json()["user_id"] == str(user_id)

    # Check FCM client has the token stored
    tokens = _fcm_client.get_tokens(user_id)
    assert fcm_token in tokens


@pytest.mark.asyncio
async def test_fcm_push_notification_dispatch(user_id: uuid.UUID):
    fcm_token = "fcm_token_sample_abc_987654321"
    _fcm_client.register_device(user_id, fcm_token)

    sent = await _fcm_client.send_push_notification(
        user_id=user_id,
        title="Facture traitée",
        body="Votre facture a été validée",
    )
    assert sent == 1


def test_websocket_connect_and_broadcast(cabinet_id: uuid.UUID):
    auth_token = create_test_token(uuid.uuid4(), cabinet_id, Role.COMPTABLE)
    client = TestClient(app)

    with client.websocket_connect("/ws") as websocket:
        # Le jeton passe dans le premier message, jamais dans l'URL
        websocket.send_text(json.dumps({"type": "auth", "token": auth_token}))
        assert json.loads(websocket.receive_text()) == {"type": "auth_ok"}
        # Ping - Pong
        websocket.send_text("ping")
        assert websocket.receive_text() == "pong"


def test_websocket_rejects_invalid_token():
    client = TestClient(app)
    with client.websocket_connect("/ws") as websocket:
        websocket.send_text(json.dumps({"type": "auth", "token": "pas-un-jwt"}))
        with pytest.raises(WebSocketDisconnect) as exc:
            websocket.receive_text()
    assert exc.value.code == 1008


def test_websocket_rejects_client_role(cabinet_id: uuid.UUID):
    """Un client ne doit pas recevoir les événements de tout le cabinet."""
    token = create_test_token(uuid.uuid4(), cabinet_id, Role.CLIENT)
    client = TestClient(app)
    with client.websocket_connect("/ws") as websocket:
        websocket.send_text(json.dumps({"type": "auth", "token": token}))
        with pytest.raises(WebSocketDisconnect) as exc:
            websocket.receive_text()
    assert exc.value.code == 1008


@pytest.mark.asyncio
async def test_notification_consumer_event_routing(cabinet_id: uuid.UUID, user_id: uuid.UUID):
    consumer = NotificationConsumer(ws_manager=_ws_manager, fcm_client=_fcm_client)

    # Register client device
    _fcm_client.register_device(user_id, "token_phone_client_12345")

    event_payload = {
        "event": QUEUE_INVOICE_EXTRACTED,
        "invoice_id": str(uuid.uuid4()),
        "cabinet_id": str(cabinet_id),
        "client_id": str(user_id),
        "fournisseur": "TotalEnergies",
        "montant_ttc": 48.50,
    }

    # Handle event: broadcasts WS and sends push
    await consumer.handle_event(QUEUE_INVOICE_EXTRACTED, event_payload)

