"""Access management service for clients (ACTIF, SUSPENDU, REVOQUE) with RabbitMQ event publishing."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.events.publisher import publish_client_status_changed, publish_client_suspended
from app.models.client import Client, StatutClient
from app.repositories.client_repository import ClientRepository
from fastapi import HTTPException, status
from shared.logging import get_logger

logger = get_logger(__name__)


class AccesService:
    def __init__(self, client_repo: ClientRepository) -> None:
        self.client_repo = client_repo

    async def update_access_status(
        self,
        client_id: uuid.UUID,
        cabinet_id: uuid.UUID,
        new_status: StatutClient,
        reason: str | None = None,
    ) -> Client:
        client = await self.client_repo.get_by_id_and_cabinet(client_id, cabinet_id)
        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client introuvable dans ce cabinet",
            )

        old_status = client.statut
        client.statut = new_status

        if new_status == StatutClient.SUSPENDU:
            client.motif_suspension = reason
            client.suspended_at = datetime.now(timezone.utc)
        elif new_status == StatutClient.ACTIF:
            client.motif_suspension = None
            client.suspended_at = None

        updated_client = await self.client_repo.update(client)

        logger.info(
            "client_access_status_changed",
            client_id=str(client_id),
            cabinet_id=str(cabinet_id),
            old_status=old_status,
            new_status=new_status,
            reason=reason,
        )

        # Propagation du statut : auth-service bloque la connexion, invoice-service les envois
        if new_status != old_status:
            await publish_client_status_changed(
                client_id=client_id,
                cabinet_id=cabinet_id,
                statut=new_status,
                reason=reason,
            )

        # Notification push au client en cas de suspension
        if new_status == StatutClient.SUSPENDU:
            await publish_client_suspended(
                client_id=client_id,
                cabinet_id=cabinet_id,
                reason=reason,
            )

        return updated_client

