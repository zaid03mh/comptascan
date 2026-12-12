"""Appel à cabinet-service pour vérifier qu'un client appartient bien au cabinet du demandeur."""

from __future__ import annotations

import uuid

import httpx
from app.core.config import settings
from fastapi import HTTPException, status
from shared.logging import get_logger

logger = get_logger(__name__)


async def fetch_client_statut(client_id: uuid.UUID, bearer_token: str) -> str | None:
    """Renvoie le statut d'accès du client, ou None s'il n'existe pas dans le cabinet du jeton.

    Le jeton du comptable est relayé tel quel : cabinet-service applique son propre filtrage
    par ``cabinet_id``, donc un client d'un autre cabinet répond 404.
    """
    url = f"{settings.CABINET_SERVICE_URL.rstrip('/')}/api/clients/{client_id}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as http:
            resp = await http.get(url, headers={"Authorization": f"Bearer {bearer_token}"})
    except httpx.HTTPError as exc:
        logger.error("cabinet_service_unreachable", error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Impossible de vérifier le dossier client pour le moment",
        ) from exc

    if resp.status_code == status.HTTP_404_NOT_FOUND:
        return None
    if resp.status_code != status.HTTP_200_OK:
        logger.error("cabinet_service_error", status_code=resp.status_code)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Impossible de vérifier le dossier client pour le moment",
        )
    return str(resp.json().get("statut", "ACTIF"))
