"""Mot de passe oublié : lien par e-mail, usage unique, expiration, fermeture des sessions."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.password_reset import PasswordReset
from app.models.user import User


@pytest.fixture
def boite_mail(monkeypatch):
    """Capture les e-mails au lieu de les envoyer."""
    envoyes: list[dict] = []

    async def faux_envoi(destinataire, sujet, texte):
        envoyes.append({"to": destinataire, "subject": sujet, "body": texte})
        return True

    import app.services.auth_service as module

    monkeypatch.setattr(module, "send_email", faux_envoi)
    return envoyes


def _jeton(mail: dict) -> str:
    return re.search(r"token=([\w\-]+)", mail["body"]).group(1)


@pytest.mark.asyncio
async def test_forgot_password_sends_link_and_reset_works_once(
    client: AsyncClient, active_user: User, boite_mail: list[dict]
):
    # Une session est ouverte avant la réinitialisation
    login = await client.post("/api/auth/login", json={"email": "client@example.com", "password": "Password123!"})
    ancien_refresh = login.json()["refresh_token"]

    resp = await client.post("/api/auth/password/forgot", json={"email": "Client@Example.com"})
    assert resp.status_code == 202
    assert len(boite_mail) == 1 and boite_mail[0]["to"] == "client@example.com"
    assert "/auth/reinitialiser?token=" in boite_mail[0]["body"]
    jeton = _jeton(boite_mail[0])

    ok = await client.post("/api/auth/password/reset", json={"token": jeton, "password": "NouveauMdp2026!"})
    assert ok.status_code == 200

    # Le lien ne sert qu'une fois
    again = await client.post("/api/auth/password/reset", json={"token": jeton, "password": "Autre2026!!"})
    assert again.status_code == 400

    # Ancien mot de passe refusé, nouveau accepté, anciennes sessions fermées
    assert (await client.post("/api/auth/login", json={"email": "client@example.com", "password": "Password123!"})).status_code == 401
    assert (await client.post("/api/auth/login", json={"email": "client@example.com", "password": "NouveauMdp2026!"})).status_code == 200
    assert (await client.post("/api/auth/refresh", json={"refresh_token": ancien_refresh})).status_code == 401


@pytest.mark.asyncio
async def test_unknown_email_gets_same_answer_and_no_mail(client: AsyncClient, boite_mail: list[dict]):
    resp = await client.post("/api/auth/password/forgot", json={"email": "personne@example.com"})
    assert resp.status_code == 202
    assert "Si un compte actif" in resp.json()["message"]
    assert boite_mail == []


@pytest.mark.asyncio
async def test_new_request_cancels_previous_link_and_expired_link_refused(
    client: AsyncClient, active_user: User, boite_mail: list[dict], db_session: AsyncSession
):
    await client.post("/api/auth/password/forgot", json={"email": "client@example.com"})
    await client.post("/api/auth/password/forgot", json={"email": "client@example.com"})
    premier, second = _jeton(boite_mail[0]), _jeton(boite_mail[1])

    assert (await client.post("/api/auth/password/reset", json={"token": premier, "password": "NouveauMdp2026!"})).status_code == 400

    # Expiration : on vieillit le lien encore valide
    reset = (await db_session.execute(select(PasswordReset).where(PasswordReset.used.is_(False)))).scalar_one()
    reset.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    await db_session.commit()
    assert (await client.post("/api/auth/password/reset", json={"token": second, "password": "NouveauMdp2026!"})).status_code == 400


@pytest.mark.asyncio
async def test_forgot_password_is_rate_limited(client: AsyncClient, active_user: User, boite_mail: list[dict]):
    from app.core.login_throttle import MAX_PAR_EMAIL

    for _ in range(MAX_PAR_EMAIL):
        assert (await client.post("/api/auth/password/forgot", json={"email": "client@example.com"})).status_code == 202
    bloque = await client.post("/api/auth/password/forgot", json={"email": "client@example.com"})
    assert bloque.status_code == 429
    assert "réinitialisation" in bloque.json()["detail"]


@pytest.mark.asyncio
async def test_invitation_sends_activation_email(client: AsyncClient, admin_user: User, boite_mail: list[dict]):
    login = await client.post("/api/auth/login", json={"email": "expert@cabinet.fr", "password": "AdminSecure2026!"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    resp = await client.post(
        "/api/auth/invite", headers=headers, json={"email": "nouveau@client.ma", "prenom": "Sara", "role": "CLIENT"}
    )
    assert resp.status_code in (200, 201)
    assert boite_mail and boite_mail[-1]["to"] == "nouveau@client.ma"
    assert "/auth/activation?token=" in boite_mail[-1]["body"]
    assert "Bonjour Sara" in boite_mail[-1]["body"]
