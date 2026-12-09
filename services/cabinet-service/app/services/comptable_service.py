"""Comptable business logic service."""

from __future__ import annotations

import uuid
from typing import Sequence

from app.models.comptable import Comptable
from app.repositories.comptable_repository import ComptableRepository
from app.schemas.comptable import ComptableCreate, ComptableUpdate
from fastapi import HTTPException, status


class ComptableService:
    def __init__(self, comptable_repo: ComptableRepository) -> None:
        self.comptable_repo = comptable_repo

    async def create_comptable(
        self, cabinet_id: uuid.UUID, data: ComptableCreate
    ) -> Comptable:
        existing = await self.comptable_repo.get_by_user_id(data.user_id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cet utilisateur est déjà enregistré comme comptable",
            )

        comptable = Comptable(
            cabinet_id=cabinet_id,
            user_id=data.user_id,
            email=data.email.strip().lower(),
            nom=data.nom,
            prenom=data.prenom,
            telephone=data.telephone,
            role=data.role,
            actif=True,
        )
        return await self.comptable_repo.create(comptable)

    async def get_comptable(
        self, comptable_id: uuid.UUID, cabinet_id: uuid.UUID
    ) -> Comptable:
        comptable = await self.comptable_repo.get_by_id(comptable_id)
        if not comptable or comptable.cabinet_id != cabinet_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comptable introuvable dans ce cabinet",
            )
        return comptable

    async def list_comptables(self, cabinet_id: uuid.UUID) -> Sequence[Comptable]:
        return await self.comptable_repo.list_by_cabinet(cabinet_id)

    async def update_comptable(
        self, comptable_id: uuid.UUID, cabinet_id: uuid.UUID, data: ComptableUpdate
    ) -> Comptable:
        comptable = await self.get_comptable(comptable_id, cabinet_id)
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(comptable, key, value)
        return await self.comptable_repo.update(comptable)

