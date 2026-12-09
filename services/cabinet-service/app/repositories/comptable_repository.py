"""Repository for Comptable operations."""

from __future__ import annotations

import uuid
from typing import Sequence

from app.models.comptable import Comptable
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class ComptableRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, comptable_id: uuid.UUID) -> Comptable | None:
        result = await self.session.execute(
            select(Comptable).where(Comptable.id == comptable_id)
        )
        return result.scalar_one_or_none()

    async def get_by_user_id(self, user_id: uuid.UUID) -> Comptable | None:
        result = await self.session.execute(
            select(Comptable).where(Comptable.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def list_by_cabinet(self, cabinet_id: uuid.UUID) -> Sequence[Comptable]:
        result = await self.session.execute(
            select(Comptable).where(Comptable.cabinet_id == cabinet_id)
        )
        return result.scalars().all()

    async def create(self, comptable: Comptable) -> Comptable:
        self.session.add(comptable)
        await self.session.commit()
        await self.session.refresh(comptable)
        return comptable

    async def update(self, comptable: Comptable) -> Comptable:
        await self.session.commit()
        await self.session.refresh(comptable)
        return comptable

