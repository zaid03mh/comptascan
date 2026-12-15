"""Client business logic service."""

from __future__ import annotations

import uuid
from typing import Sequence

from app.events.publisher import enqueue_client_assigned, enqueue_client_status_changed
from app.models.comptable import Comptable
from app.models.client import Client, StatutClient
from app.repositories.client_repository import ClientRepository
from app.schemas.client import ClientCreate, ClientUpdate
from fastapi import HTTPException, status
from sqlalchemy import select


class ClientService:
    def __init__(
        self,
        client_repo: ClientRepository,
        is_admin: bool = True,
        self_comptable_id: uuid.UUID | None = None,
    ) -> None:
        """``is_admin`` : seul un administrateur choisit le comptable affecté à un client.
        ``self_comptable_id`` : fiche du comptable connecté, affecté d'office aux clients qu'il crée."""
        self.client_repo = client_repo
        self.is_admin = is_admin
        self.self_comptable_id = self_comptable_id

    async def _comptable_user_id(self, comptable_id: uuid.UUID | None, cabinet_id: uuid.UUID) -> uuid.UUID | None:
        """Compte utilisateur du comptable ; refuse un comptable d'un autre cabinet."""
        if comptable_id is None:
            return None
        comptable = (
            await self.client_repo.session.execute(
                select(Comptable).where(Comptable.id == comptable_id, Comptable.cabinet_id == cabinet_id)
            )
        ).scalar_one_or_none()
        if comptable is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Collaborateur introuvable dans ce cabinet",
            )
        return comptable.user_id

    def _ensure_can_assign(self) -> None:
        if not self.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Seul un administrateur du cabinet peut affecter un client à un collaborateur",
            )

    async def create_client(
        self, cabinet_id: uuid.UUID, data: ClientCreate
    ) -> Client:
        if data.user_id is not None:
            existing = await self.client_repo.get_by_id_and_cabinet(data.user_id, cabinet_id)
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Ce compte client est déjà rattaché à un dossier",
                )
        comptable_affecte_id = data.comptable_affecte_id
        if comptable_affecte_id is not None:
            self._ensure_can_assign()
        elif not self.is_admin:
            comptable_affecte_id = self.self_comptable_id
        comptable_user_id = await self._comptable_user_id(comptable_affecte_id, cabinet_id)

        client = Client(
            id=data.user_id or uuid.uuid4(),
            cabinet_id=cabinet_id,
            comptable_affecte_id=comptable_affecte_id,
            nom=data.nom,
            ice=data.ice,
            identifiant_fiscal=data.identifiant_fiscal,
            registre_commerce=data.registre_commerce,
            forme_juridique=data.forme_juridique,
            email_contact=data.email_contact.strip().lower(),
            telephone=data.telephone,
            adresse=data.adresse,
            code_postal=data.code_postal,
            ville=data.ville,
            statut=StatutClient.ACTIF,
        )
        # Les autres services (invoice-service) tiennent une projection client → cabinet :
        # elle leur permet de refuser un dépôt pour le client d'un autre cabinet.
        enqueue_client_status_changed(
            self.client_repo.session,
            client_id=client.id,
            cabinet_id=cabinet_id,
            statut=StatutClient.ACTIF.value,
            reason="creation",
        )
        if comptable_user_id is not None:
            enqueue_client_assigned(
                self.client_repo.session, client.id, cabinet_id, comptable_user_id
            )
        return await self.client_repo.create(client)

    async def get_client(
        self, client_id: uuid.UUID, cabinet_id: uuid.UUID
    ) -> Client:
        client = await self.client_repo.get_by_id_and_cabinet(client_id, cabinet_id)
        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client introuvable dans ce cabinet",
            )
        return client

    async def list_clients(
        self,
        cabinet_id: uuid.UUID,
        statut: StatutClient | None = None,
        comptable_id: uuid.UUID | None = None,
    ) -> Sequence[Client]:
        return await self.client_repo.list_by_cabinet(
            cabinet_id=cabinet_id,
            statut=statut,
            comptable_id=comptable_id,
        )

    async def update_client(
        self, client_id: uuid.UUID, cabinet_id: uuid.UUID, data: ClientUpdate
    ) -> Client:
        client = await self.get_client(client_id, cabinet_id)
        update_data = data.model_dump(exclude_unset=True)
        if "comptable_affecte_id" in update_data and update_data["comptable_affecte_id"] != client.comptable_affecte_id:
            self._ensure_can_assign()
            comptable_user_id = await self._comptable_user_id(update_data["comptable_affecte_id"], cabinet_id)
            enqueue_client_assigned(self.client_repo.session, client.id, cabinet_id, comptable_user_id)
        for key, value in update_data.items():
            setattr(client, key, value)
        return await self.client_repo.update(client)

