"""Cabinet routes."""

from __future__ import annotations

import uuid
from typing import Annotated

from app.api.deps import CurrentUser, get_cabinet_service
from app.schemas.cabinet import CabinetRead, CabinetUpdate
from app.services.cabinet_service import CabinetService
from fastapi import APIRouter, Depends, HTTPException, status
from shared.security import Role, TokenPayload, require_role

router = APIRouter(prefix="/cabinets", tags=["cabinets"])


# Pas de création de cabinet par l'API publique : elle se fait en ligne de commande
# sur le serveur (python -m app.cli create-cabinet), avant de créer son administrateur.


def _ensure_own_cabinet(cabinet_id: uuid.UUID, current_user: TokenPayload) -> None:
    """Un collaborateur n'accède qu'à son propre cabinet (404 pour ne rien révéler des autres)."""
    if str(cabinet_id) != current_user.cabinet_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cabinet introuvable")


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
    current_user: CurrentUser,
    cabinet_service: Annotated[CabinetService, Depends(get_cabinet_service)],
) -> CabinetRead:
    _ensure_own_cabinet(cabinet_id, current_user)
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
    current_user: CurrentUser,
    cabinet_service: Annotated[CabinetService, Depends(get_cabinet_service)],
) -> CabinetRead:
    _ensure_own_cabinet(cabinet_id, current_user)
    return await cabinet_service.update_cabinet(cabinet_id, data)

