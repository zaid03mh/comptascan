"""Unit and integration tests for auth-service."""

from __future__ import annotations

import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import StatutCompte, User
from app.services.password import hash_password
from shared.security import Role


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "auth-service"}


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, active_user: User):
    response = await client.post(
        "/api/auth/login",
        json={"email": "client@example.com", "password": "Password123!"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["role"] == Role.CLIENT
    assert data["user_id"] == str(active_user.id)
    assert data["cabinet_id"] == str(active_user.cabinet_id)


@pytest.mark.asyncio
async def test_login_invalid_password(client: AsyncClient, active_user: User):
    response = await client.post(
        "/api/auth/login",
        json={"email": "client@example.com", "password": "WrongPassword"},
    )
    assert response.status_code == 401
    assert "Identifiants invalides" in response.json()["detail"]


@pytest.mark.asyncio
async def test_login_suspended_account(client: AsyncClient, db_session: AsyncSession, sample_cabinet_id: uuid.UUID):
    user = User(
        id=uuid.uuid4(),
        cabinet_id=sample_cabinet_id,
        email="suspended@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.CLIENT,
        statut=StatutCompte.SUSPENDU,
    )
    db_session.add(user)
    await db_session.commit()

    response = await client.post(
        "/api/auth/login",
        json={"email": "suspended@example.com", "password": "Password123!"},
    )
    assert response.status_code == 403
    assert "Compte suspendu" in response.json()["detail"]


@pytest.mark.asyncio
async def test_refresh_token_rotation(client: AsyncClient, active_user: User):
    # First login to get tokens
    login_resp = await client.post(
        "/api/auth/login",
        json={"email": "client@example.com", "password": "Password123!"},
    )
    assert login_resp.status_code == 200
    tokens = login_resp.json()
    first_refresh = tokens["refresh_token"]

    # Use refresh token
    refresh_resp = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": first_refresh},
    )
    assert refresh_resp.status_code == 200
    new_tokens = refresh_resp.json()
    assert "access_token" in new_tokens
    assert "refresh_token" in new_tokens
    assert new_tokens["refresh_token"] != first_refresh

    # Using the old refresh token must fail because it was rotated and revoked
    old_use_resp = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": first_refresh},
    )
    assert old_use_resp.status_code == 401


@pytest.mark.asyncio
async def test_logout(client: AsyncClient, active_user: User):
    login_resp = await client.post(
        "/api/auth/login",
        json={"email": "client@example.com", "password": "Password123!"},
    )
    refresh_token = login_resp.json()["refresh_token"]

    logout_resp = await client.post(
        "/api/auth/logout",
        json={"refresh_token": refresh_token},
    )
    assert logout_resp.status_code == 200
    assert logout_resp.json()["message"] == "Déconnexion réussie"

    # Refresh after logout should fail
    attempt_refresh = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert attempt_refresh.status_code == 401


@pytest.mark.asyncio
async def test_invitation_and_activation_flow(
    client: AsyncClient, admin_user: User, sample_cabinet_id: uuid.UUID
):
    # Admin logs in
    admin_login = await client.post(
        "/api/auth/login",
        json={"email": "expert@cabinet.fr", "password": "AdminSecure2026!"},
    )
    admin_token = admin_login.json()["access_token"]

    # Admin creates invitation for new client
    invite_resp = await client.post(
        "/api/auth/invite",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "email": "nouveau.client@entreprise.fr",
            "cabinet_id": str(sample_cabinet_id),
            "role": Role.CLIENT,
            "nom": "Martin",
            "prenom": "Lucas",
        },
    )
    assert invite_resp.status_code == 201
    invite_data = invite_resp.json()
    assert "token" in invite_data
    assert invite_data["user_id"] is not None
    activation_token = invite_data["token"]

    # Client activates their account
    activate_resp = await client.post(
        "/api/auth/activate",
        json={
            "token": activation_token,
            "password": "NewSecretPassword123!",
            "nom": "Martin",
            "prenom": "Lucas",
        },
    )
    assert activate_resp.status_code == 200
    activation_result = activate_resp.json()
    assert "access_token" in activation_result
    assert activation_result["role"] == Role.CLIENT

    # Client can immediately log in with their chosen password
    client_login = await client.post(
        "/api/auth/login",
        json={
            "email": "nouveau.client@entreprise.fr",
            "password": "NewSecretPassword123!",
        },
    )
    assert client_login.status_code == 200


@pytest.mark.asyncio
async def test_get_me_authenticated(client: AsyncClient, active_user: User):
    login_resp = await client.post(
        "/api/auth/login",
        json={"email": "client@example.com", "password": "Password123!"},
    )
    token = login_resp.json()["access_token"]

    me_resp = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_resp.status_code == 200
    data = me_resp.json()
    assert data["email"] == "client@example.com"
    assert data["role"] == Role.CLIENT
    assert data["nom"] == "Dupont"



@pytest.mark.asyncio
async def test_client_suspension_blocks_login_and_refresh(
    client: AsyncClient, db_session: AsyncSession, active_user: User
):
    from datetime import datetime, timezone

    from app.events.consumers import handle_client_status_changed
    from shared.events import ClientStatusChanged

    login = await client.post(
        "/api/auth/login", json={"email": "client@example.com", "password": "Password123!"}
    )
    refresh_token = login.json()["refresh_token"]

    def status_event(statut: str) -> ClientStatusChanged:
        return ClientStatusChanged(
            client_id=active_user.id,
            cabinet_id=active_user.cabinet_id,
            statut=statut,
            changed_at=datetime.now(timezone.utc),
        )

    # Le cabinet suspend le client : sessions révoquées, connexion refusée
    await handle_client_status_changed(status_event("SUSPENDU"), session=db_session)
    refused_refresh = await client.post("/api/auth/refresh", json={"refresh_token": refresh_token})
    assert refused_refresh.status_code == 401
    refused_login = await client.post(
        "/api/auth/login", json={"email": "client@example.com", "password": "Password123!"}
    )
    assert refused_login.status_code == 403

    # Réactivation : le client peut de nouveau se connecter
    await handle_client_status_changed(status_event("ACTIF"), session=db_session)
    again = await client.post(
        "/api/auth/login", json={"email": "client@example.com", "password": "Password123!"}
    )
    assert again.status_code == 200


@pytest.mark.asyncio
async def test_login_brute_force_is_throttled(client: AsyncClient, active_user: User):
    from app.core.login_throttle import MAX_PAR_EMAIL, MAX_PAR_IP

    bad = {"email": "client@example.com", "password": "WrongPassword"}
    for _ in range(MAX_PAR_EMAIL):
        assert (await client.post("/api/auth/login", json=bad)).status_code == 401

    # Bloqué, même avec le bon mot de passe : l'attaquant n'apprend rien
    blocked = await client.post("/api/auth/login", json={"email": "client@example.com", "password": "Password123!"})
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0

    # Par IP : changer d'e-mail ne permet pas de continuer
    ip = {"X-Real-Ip": "203.0.113.7"}
    for i in range(MAX_PAR_IP):
        r = await client.post("/api/auth/login", headers=ip, json={"email": f"u{i}@x.ma", "password": "x"})
        assert r.status_code == 401
    r = await client.post("/api/auth/login", headers=ip, json={"email": "autre@x.ma", "password": "x"})
    assert r.status_code == 429


@pytest.mark.asyncio
async def test_web_cookie_mode_keeps_refresh_token_out_of_javascript(
    client: AsyncClient, active_user: User, monkeypatch
):
    from app.core.config import settings

    # Le client de test parle en http:// : un cookie Secure ne lui serait pas renvoyé
    monkeypatch.setattr(settings, "REFRESH_COOKIE_SECURE", False)
    web = {"X-Auth-Mode": "cookie"}
    login = await client.post("/api/auth/login", headers=web,
                              json={"email": "client@example.com", "password": "Password123!"})
    assert login.status_code == 200
    assert login.json()["refresh_token"] == ""  # rien de durable lisible par la page
    cookie = login.headers["set-cookie"].lower()
    assert "comptascan_refresh=" in cookie and "httponly" in cookie and "samesite=strict" in cookie
    assert "path=/api/auth" in cookie

    # Refresh sans corps : le cookie suffit, et il est renouvelé (rotation)
    refreshed = await client.post("/api/auth/refresh", headers=web)
    assert refreshed.status_code == 200 and refreshed.json()["access_token"]

    logout = await client.post("/api/auth/logout", headers=web)
    assert logout.status_code == 200
    client.cookies.clear()
    assert (await client.post("/api/auth/refresh", headers=web)).status_code == 401
