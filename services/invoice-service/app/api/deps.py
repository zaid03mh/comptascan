"""FastAPI dependencies for invoice-service."""

from __future__ import annotations

from typing import Annotated

from app.core.database import get_db
from app.repositories.facture_repository import FactureRepository
from app.services.facture_service import FactureService
from app.services.storage_service import StorageService
from fastapi import Depends
from shared.security import TokenPayload, get_current_user
from sqlalchemy.ext.asyncio import AsyncSession

_storage_service = StorageService()


def get_storage_service() -> StorageService:
    return _storage_service


def get_facture_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> FactureRepository:
    return FactureRepository(session)


def get_facture_service(
    repo: Annotated[FactureRepository, Depends(get_facture_repository)],
    storage: Annotated[StorageService, Depends(get_storage_service)],
) -> FactureService:
    return FactureService(facture_repo=repo, storage_service=storage)


CurrentUser = Annotated[TokenPayload, Depends(get_current_user)]

