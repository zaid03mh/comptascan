"""Comptables routes."""

from __future__ import annotations

import uuid
from typing import Annotated, Sequence

from app.api.deps import CurrentUser, get_comptable_service
from app.schemas.comptable import ComptableCreate, ComptableRead, ComptableUpdate
from app.services.comptable_service import ComptableService
from fastapi import APIRouter, Depends, status
from shared.security import Role, require_role

router = APIRouter(prefix="/comptables", tags=["comptables"])


@router.post(
    "",
    response_model=ComptableRead,
    status_code=status.HTTP_201_CREATED,
    summary="Ajouter un collaborateur comptable au cabinet",
    dependencies=[require_role(Role.ADMIN_CABINET)],
)
async def create_comptable(
    data: ComptableCreate,
    current_user: CurrentUser,
    comptable_service: Annotated[ComptableService, Depends(get_comptable_service)],
) -> ComptableRead:
    return await comptable_service.create_comptable(
        cabinet_id=uuid.UUID(current_user.cabinet_id),
        data=data,
    )


@router.get(
    "",
    response_model=Sequence[ComptableRead],
    summary="Lister les collaborateurs du cabinet",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE)],
)
async def list_comptables(
    current_user: CurrentUser,
    comptable_service: Annotated[ComptableService, Depends(get_comptable_service)],
) -> Sequence[ComptableRead]:
    return await comptable_service.list_comptables(
        cabinet_id=uuid.UUID(current_user.cabinet_id)
    )


@router.get(
    "/{comptable_id}",
    response_model=ComptableRead,
    summary="Consulter la fiche d'un comptable",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE)],
)
async def get_comptable(
    comptable_id: uuid.UUID,
    current_user: CurrentUser,
    comptable_service: Annotated[ComptableService, Depends(get_comptable_service)],
) -> ComptableRead:
    return await comptable_service.get_comptable(
        comptable_id=comptable_id,
        cabinet_id=uuid.UUID(current_user.cabinet_id),
    )


@router.put(
    "/{comptable_id}",
    response_model=ComptableRead,
    summary="Mettre à jour un comptable",
    dependencies=[require_role(Role.ADMIN_CABINET)],
)
async def update_comptable(
    comptable_id: uuid.UUID,
    data: ComptableUpdate,
    current_user: CurrentUser,
    comptable_service: Annotated[ComptableService, Depends(get_comptable_service)],
) -> ComptableRead:
    return await comptable_service.update_comptable(
        comptable_id=comptable_id,
        cabinet_id=uuid.UUID(current_user.cabinet_id),
        data=data,
    )

