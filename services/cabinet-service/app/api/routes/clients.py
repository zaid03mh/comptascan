"""Clients routes (portefeuille clients, fiches, statut d'accès)."""

from __future__ import annotations

import uuid
from typing import Annotated, Sequence

from app.api.deps import (
    CurrentUser,
    get_acces_service,
    get_client_service,
)
from app.models.client import StatutClient
from app.schemas.client import (
    ClientCreate,
    ClientRead,
    ClientStatusUpdate,
    ClientUpdate,
)
from app.services.acces_service import AccesService
from app.services.client_service import ClientService
from fastapi import APIRouter, Depends, Query, status
from shared.security import Role, require_role

router = APIRouter(prefix="/clients", tags=["clients"])


@router.post(
    "",
    response_model=ClientRead,
    status_code=status.HTTP_201_CREATED,
    summary="Ajouter une entreprise cliente au portefeuille",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE)],
)
async def create_client(
    data: ClientCreate,
    current_user: CurrentUser,
    client_service: Annotated[ClientService, Depends(get_client_service)],
) -> ClientRead:
    return await client_service.create_client(
        cabinet_id=uuid.UUID(current_user.cabinet_id),
        data=data,
    )


@router.get(
    "",
    response_model=Sequence[ClientRead],
    summary="Portefeuille Clients (avec filtres statut et collaborateur)",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE)],
)
async def list_clients(
    current_user: CurrentUser,
    client_service: Annotated[ClientService, Depends(get_client_service)],
    statut: StatutClient | None = Query(None, description="Filtrer par statut d'accès"),
    comptable_id: uuid.UUID | None = Query(None, description="Filtrer par collaborateur assigné"),
) -> Sequence[ClientRead]:
    return await client_service.list_clients(
        cabinet_id=uuid.UUID(current_user.cabinet_id),
        statut=statut,
        comptable_id=comptable_id,
    )


@router.get(
    "/me",
    response_model=ClientRead,
    summary="Fiche de l'entreprise cliente connectée",
    dependencies=[require_role(Role.CLIENT)],
)
async def get_my_client_profile(
    current_user: CurrentUser,
    client_service: Annotated[ClientService, Depends(get_client_service)],
) -> ClientRead:
    # Pour un utilisateur rôle CLIENT, le sub ou client_id associé
    return await client_service.get_client(
        client_id=uuid.UUID(current_user.sub),
        cabinet_id=uuid.UUID(current_user.cabinet_id),
    )


@router.get(
    "/{client_id}",
    response_model=ClientRead,
    summary="Fiche détaillée d'un client",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE)],
)
async def get_client(
    client_id: uuid.UUID,
    current_user: CurrentUser,
    client_service: Annotated[ClientService, Depends(get_client_service)],
) -> ClientRead:
    return await client_service.get_client(
        client_id=client_id,
        cabinet_id=uuid.UUID(current_user.cabinet_id),
    )


@router.put(
    "/{client_id}",
    response_model=ClientRead,
    summary="Mettre à jour les informations d'un client",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE)],
)
async def update_client(
    client_id: uuid.UUID,
    data: ClientUpdate,
    current_user: CurrentUser,
    client_service: Annotated[ClientService, Depends(get_client_service)],
) -> ClientRead:
    return await client_service.update_client(
        client_id=client_id,
        cabinet_id=uuid.UUID(current_user.cabinet_id),
        data=data,
    )


@router.patch(
    "/{client_id}/statut",
    response_model=ClientRead,
    summary="Modifier le statut d'accès (ACTIF, SUSPENDU, REVOQUE)",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE)],
)
async def update_client_status(
    client_id: uuid.UUID,
    data: ClientStatusUpdate,
    current_user: CurrentUser,
    acces_service: Annotated[AccesService, Depends(get_acces_service)],
) -> ClientRead:
    return await acces_service.update_access_status(
        client_id=client_id,
        cabinet_id=uuid.UUID(current_user.cabinet_id),
        new_status=data.statut,
        reason=data.motif,
    )

