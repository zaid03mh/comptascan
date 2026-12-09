"""Repository for Cabinet operations."""

from __future__ import annotations

import uuid
from typing import Sequence

from app.models.cabinet import Cabinet
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class CabinetRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, cabinet_id: uuid.UUID) -> Cabinet | None:
        result = await self.session.execute(
            select(Cabinet).where(Cabinet.id == cabinet_id)
        )
        return result.scalar_one_or_none()

    async def create(self, cabinet: Cabinet) -> Cabinet:
        self.session.add(cabinet)
        await self.session.commit()
        await self.session.refresh(cabinet)
        return cabinet

    async def update(self, cabinet: Cabinet) -> Cabinet:
        await self.session.commit()
        await self.session.refresh(cabinet)
        return cabinet

    async def list_all(self) -> Sequence[Cabinet]:
        result = await self.session.execute(select(Cabinet))
        return result.scalars().all()

