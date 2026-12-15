"""Repository for Client operations."""

from __future__ import annotations

import uuid
from typing import Sequence

from app.models.client import Client, StatutClient
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession


class ClientRepository:
    def __init__(self, session: AsyncSession, comptable_scope: uuid.UUID | None = None) -> None:
        """``comptable_scope`` (fiche comptable de l'utilisateur COMPTABLE) : seuls ses clients et
        les clients non affectés sont visibles. None = tout le cabinet (administrateur)."""
        self.session = session
        self.comptable_scope = comptable_scope

    def _scope(self, query):
        if self.comptable_scope is None:
            return query
        return query.where(
            or_(Client.comptable_affecte_id.is_(None), Client.comptable_affecte_id == self.comptable_scope)
        )

    async def get_by_id(self, client_id: uuid.UUID) -> Client | None:
        result = await self.session.execute(
            select(Client).where(Client.id == client_id)
        )
        return result.scalar_one_or_none()

    async def get_by_id_and_cabinet(
        self, client_id: uuid.UUID, cabinet_id: uuid.UUID
    ) -> Client | None:
        result = await self.session.execute(
            self._scope(
                select(Client).where(
                    Client.id == client_id,
                    Client.cabinet_id == cabinet_id,
                )
            )
        )
        return result.scalar_one_or_none()

    async def list_by_cabinet(
        self,
        cabinet_id: uuid.UUID,
        statut: StatutClient | None = None,
        comptable_id: uuid.UUID | None = None,
    ) -> Sequence[Client]:
        query = select(Client).where(Client.cabinet_id == cabinet_id)
        if statut is not None:
            query = query.where(Client.statut == statut)
        if comptable_id is not None:
            query = query.where(Client.comptable_affecte_id == comptable_id)

        query = self._scope(query).order_by(Client.nom.asc())
        result = await self.session.execute(query)
        return result.scalars().all()

    async def create(self, client: Client) -> Client:
        self.session.add(client)
        await self.session.commit()
        await self.session.refresh(client)
        return client

    async def update(self, client: Client) -> Client:
        await self.session.commit()
        await self.session.refresh(client)
        return client

