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
from shared.security import TokenPayload, get_current_user
from sqlalchemy.ext.asyncio import AsyncSession


def get_cabinet_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> CabinetRepository:
    return CabinetRepository(session)


def get_comptable_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ComptableRepository:
    return ComptableRepository(session)


def get_client_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ClientRepository:
    return ClientRepository(session)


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
) -> ClientService:
    return ClientService(repo)


def get_acces_service(
    repo: Annotated[ClientRepository, Depends(get_client_repository)],
) -> AccesService:
    return AccesService(repo)


CurrentUser = Annotated[TokenPayload, Depends(get_current_user)]

