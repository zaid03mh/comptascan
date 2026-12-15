"""Refresh token du web dans un cookie HttpOnly.

Le front web envoie l'en-tête ``X-Auth-Mode: cookie`` : le refresh token est alors posé dans
un cookie HttpOnly / Secure / SameSite=Strict limité à /api/auth, et retiré du corps de la
réponse. Aucun jeton durable n'est donc accessible au JavaScript de la page (ni à une XSS).
L'app mobile, qui range ses jetons dans le stockage sécurisé du téléphone, garde le mode corps.
"""

from __future__ import annotations

from app.core.config import settings
from app.schemas.auth import TokenResponse
from fastapi import Request, Response

COOKIE_NAME = "comptascan_refresh"
COOKIE_PATH = "/api/auth"


def wants_cookie(request: Request) -> bool:
    return request.headers.get("x-auth-mode", "").lower() == "cookie"


def deliver(request: Request, response: Response, tokens: TokenResponse) -> TokenResponse:
    if not wants_cookie(request):
        return tokens
    response.set_cookie(
        COOKIE_NAME,
        tokens.refresh_token,
        max_age=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path=COOKIE_PATH,
        httponly=True,
        secure=settings.REFRESH_COOKIE_SECURE,
        samesite="strict",
    )
    return tokens.model_copy(update={"refresh_token": ""})


def read(request: Request, body_token: str | None) -> str | None:
    return body_token or request.cookies.get(COOKIE_NAME)


def clear(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path=COOKIE_PATH, httponly=True,
                           secure=settings.REFRESH_COOKIE_SECURE, samesite="strict")
