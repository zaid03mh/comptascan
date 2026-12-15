"""FastAPI dependencies for cabinet-service."""

from __future__ import annotations

from typing import Annotated

from app.core.database import get_db
from app.repositories.cabinet_repository import CabinetRepository
from app.repositories.client_repository import ClientRepository
from app.repositories.comptable_repository import ComptableRepository
from app.services.acces_service import AccesService
from app.services.cabinet_service import CabinetService
from app.services.client_service import ClientService
from app.services.comptable_service import ComptableService
from fastapi import Depends
import uuid

from app.models.comptable import Comptable
from shared.security import Role, TokenPayload, get_current_user
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def get_cabinet_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> CabinetRepository:
    return CabinetRepository(session)


def get_comptable_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ComptableRepository:
    return ComptableRepository(session)


# Un comptable sans fiche collaborateur ne voit que les clients non affectés
_AUCUNE_FICHE = uuid.UUID(int=0)


async def get_self_comptable_id(
    session: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[TokenPayload, Depends(get_current_user)],
) -> uuid.UUID | None:
    """Fiche collaborateur de l'utilisateur COMPTABLE connecté (None pour les autres rôles)."""
    if current_user.role != Role.COMPTABLE:
        return None
    comptable_id = (
        await session.execute(select(Comptable.id).where(Comptable.user_id == uuid.UUID(current_user.sub)))
    ).scalar_one_or_none()
    return comptable_id or _AUCUNE_FICHE


def get_client_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
    self_comptable_id: Annotated[uuid.UUID | None, Depends(get_self_comptable_id)],
) -> ClientRepository:
    # Un comptable ne voit que ses clients et ceux qui ne sont affectés à personne
    return ClientRepository(session, comptable_scope=self_comptable_id)


def get_cabinet_service(
    repo: Annotated[CabinetRepository, Depends(get_cabinet_repository)],
) -> CabinetService:
    return CabinetService(repo)


def get_comptable_service(
    repo: Annotated[ComptableRepository, Depends(get_comptable_repository)],
) -> ComptableService:
    return ComptableService(repo)


def get_client_service(
    repo: Annotated[ClientRepository, Depends(get_client_repository)],
    current_user: Annotated[TokenPayload, Depends(get_current_user)],
    self_comptable_id: Annotated[uuid.UUID | None, Depends(get_self_comptable_id)],
) -> ClientService:
    return ClientService(
        repo,
        is_admin=current_user.role == Role.ADMIN_CABINET,
        self_comptable_id=None if self_comptable_id == _AUCUNE_FICHE else self_comptable_id,
    )


def get_acces_service(
    repo: Annotated[ClientRepository, Depends(get_client_repository)],
) -> AccesService:
    return AccesService(repo)


CurrentUser = Annotated[TokenPayload, Depends(get_current_user)]

