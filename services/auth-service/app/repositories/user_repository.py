"""Repository for User and Invitation operations."""

from __future__ import annotations

import uuid
from typing import Sequence

from app.models.invitation import Invitation
from app.models.password_reset import PasswordReset
from app.models.user import User
from sqlalchemy import select, update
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

    # ── Mot de passe oublié ───────────────────────────
    async def create_password_reset(self, reset: PasswordReset) -> PasswordReset:
        self.session.add(reset)
        await self.session.commit()
        return reset

    async def get_password_reset_by_hash(self, token_hash: str) -> PasswordReset | None:
        result = await self.session.execute(select(PasswordReset).where(PasswordReset.token_hash == token_hash))
        return result.scalar_one_or_none()

    async def invalidate_password_resets(self, user_id: uuid.UUID) -> None:
        """Rend inutilisables tous les liens de réinitialisation encore ouverts de l'utilisateur."""
        await self.session.execute(
            update(PasswordReset)
            .where(PasswordReset.user_id == user_id, PasswordReset.used.is_(False))
            .values(used=True)
        )

    async def get_by_cabinet(self, cabinet_id: uuid.UUID) -> Sequence[User]:
        result = await self.session.execute(
            select(User).where(User.cabinet_id == cabinet_id)
        )
        return result.scalars().all()

