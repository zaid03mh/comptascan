"""Réglages HTTP communs aux services FastAPI."""

from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

DEFAULT_CORS_ORIGINS = "http://localhost,http://localhost:4200"


def cors_origins() -> list[str]:
    """Origines autorisées, lues dans CORS_ORIGINS (liste séparée par des virgules)."""
    raw = os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
    return [origin.strip() for origin in raw.split(",") if origin.strip() and origin.strip() != "*"]


def add_cors(app: FastAPI) -> None:
    """CORS restreint à des origines explicites (jamais « * »).

    Les credentials sont autorisés pour le cookie HttpOnly du refresh token web (/api/auth),
    utile seulement en développement (ng serve sur :4200) ; en production tout est same-origin.
    """
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins(),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Auth-Mode"],
        expose_headers=["X-Total-Count"],
    )
