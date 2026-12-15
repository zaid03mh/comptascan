"""Cabinet business logic service."""

from __future__ import annotations

import uuid
from typing import Sequence

from app.models.cabinet import Cabinet
from app.repositories.cabinet_repository import CabinetRepository
from app.schemas.cabinet import CabinetCreate, CabinetUpdate
from fastapi import HTTPException, status


class CabinetService:
    def __init__(self, cabinet_repo: CabinetRepository) -> None:
        self.cabinet_repo = cabinet_repo

    async def create_cabinet(self, data: CabinetCreate) -> Cabinet:
        cabinet = Cabinet(
            nom=data.nom,
            ice=data.ice,
            identifiant_fiscal=data.identifiant_fiscal,
            registre_commerce=data.registre_commerce,
            email=data.email,
            telephone=data.telephone,
            adresse=data.adresse,
            code_postal=data.code_postal,
            ville=data.ville,
        )
        return await self.cabinet_repo.create(cabinet)

    async def get_cabinet(self, cabinet_id: uuid.UUID) -> Cabinet:
        cabinet = await self.cabinet_repo.get_by_id(cabinet_id)
        if not cabinet:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cabinet introuvable",
            )
        return cabinet

    async def update_cabinet(self, cabinet_id: uuid.UUID, data: CabinetUpdate) -> Cabinet:
        cabinet = await self.get_cabinet(cabinet_id)
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(cabinet, key, value)
        return await self.cabinet_repo.update(cabinet)

    async def list_cabinets(self) -> Sequence[Cabinet]:
        return await self.cabinet_repo.list_all()

