"""Repository for User and Invitation operations."""

from __future__ import annotations

import uuid
from typing import Sequence

from app.models.invitation import Invitation
from app.models.user import User
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(
            select(User).where(User.email == email.strip().lower())
        )
        return result.scalar_one_or_none()

    async def create(self, user: User) -> User:
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def update(self, user: User) -> User:
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def create_invitation(self, invitation: Invitation) -> Invitation:
        self.session.add(invitation)
        await self.session.commit()
        await self.session.refresh(invitation)
        return invitation

    async def get_invitation_by_hash(self, token_hash: str) -> Invitation | None:
        result = await self.session.execute(
            select(Invitation).where(Invitation.token_hash == token_hash)
        )
        return result.scalar_one_or_none()

    async def mark_invitation_used(self, invitation: Invitation) -> Invitation:
        invitation.used = True
        await self.session.commit()
        await self.session.refresh(invitation)
        return invitation

    async def get_by_cabinet(self, cabinet_id: uuid.UUID) -> Sequence[User]:
        result = await self.session.execute(
            select(User).where(User.cabinet_id == cabinet_id)
        )
        return result.scalars().all()

