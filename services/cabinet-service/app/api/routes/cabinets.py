"""Cabinet routes."""

from __future__ import annotations

import uuid
from typing import Annotated

from app.api.deps import CurrentUser, get_cabinet_service
from app.schemas.cabinet import CabinetCreate, CabinetRead, CabinetUpdate
from app.services.cabinet_service import CabinetService
from fastapi import APIRouter, Depends, status
from shared.security import Role, require_role

router = APIRouter(prefix="/cabinets", tags=["cabinets"])


@router.post(
    "",
    response_model=CabinetRead,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un nouveau cabinet",
)
async def create_cabinet(
    data: CabinetCreate,
    cabinet_service: Annotated[CabinetService, Depends(get_cabinet_service)],
) -> CabinetRead:
    return await cabinet_service.create_cabinet(data)


@router.get(
    "/current",
    response_model=CabinetRead,
    summary="Cabinet de l'utilisateur connecté",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE, Role.CLIENT)],
)
async def get_current_cabinet(
    current_user: CurrentUser,
    cabinet_service: Annotated[CabinetService, Depends(get_cabinet_service)],
) -> CabinetRead:
    return await cabinet_service.get_cabinet(uuid.UUID(current_user.cabinet_id))


@router.get(
    "/{cabinet_id}",
    response_model=CabinetRead,
    summary="Détails d'un cabinet",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE)],
)
async def get_cabinet(
    cabinet_id: uuid.UUID,
    cabinet_service: Annotated[CabinetService, Depends(get_cabinet_service)],
) -> CabinetRead:
    return await cabinet_service.get_cabinet(cabinet_id)


@router.put(
    "/{cabinet_id}",
    response_model=CabinetRead,
    summary="Mettre à jour un cabinet",
    dependencies=[require_role(Role.ADMIN_CABINET)],
)
async def update_cabinet(
    cabinet_id: uuid.UUID,
    data: CabinetUpdate,
    cabinet_service: Annotated[CabinetService, Depends(get_cabinet_service)],
) -> CabinetRead:
    return await cabinet_service.update_cabinet(cabinet_id, data)

