"""Facture routes (upload, historique, détail, correction, validation, export)."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Annotated, Literal, Sequence

from app.api.deps import CurrentUser, get_facture_service, get_storage_service
from app.models.facture import StatutFacture
from app.schemas.facture import (
    FactureCorrectionRequest,
    FactureListItem,
    FactureRead,
    FactureUploadResponse,
    FactureValidationRequest,
)
from app.services.facture_service import FactureService
from app.services.storage_service import StorageService
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from shared.security import Role, require_role

router = APIRouter(prefix="/factures", tags=["factures"])


@router.post(
    "/upload",
    response_model=FactureUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Téléverser une photo / scan de facture (Mobile client ou Comptable)",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE, Role.CLIENT)],
)
async def upload_facture(
    request: Request,
    current_user: CurrentUser,
    facture_service: Annotated[FactureService, Depends(get_facture_service)],
    file: UploadFile = File(...),
    client_id: uuid.UUID | None = Form(None),
) -> FactureUploadResponse:
    cabinet_id = uuid.UUID(current_user.cabinet_id)

    # Si c'est un client qui upload, son client_id est son user id (sub)
    if current_user.role == Role.CLIENT:
        target_client_id = uuid.UUID(current_user.sub)
    else:
        if not client_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="client_id est obligatoire pour un collaborateur comptable",
            )
        target_client_id = client_id
        # Un collaborateur ne peut déposer que pour un client de son propre cabinet
        bearer_token = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
        await facture_service.ensure_client_in_cabinet(target_client_id, cabinet_id, bearer_token)

    return await facture_service.upload_facture(
        file=file,
        cabinet_id=cabinet_id,
        client_id=target_client_id,
        user_id=uuid.UUID(current_user.sub),
    )


@router.get(
    "",
    response_model=Sequence[FactureListItem],
    summary="Historique des justificatifs (avec filtres client, date, statut)",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE, Role.CLIENT)],
)
async def list_factures(
    current_user: CurrentUser,
    response: Response,
    facture_service: Annotated[FactureService, Depends(get_facture_service)],
    client_id: uuid.UUID | None = Query(None, description="Filtrer par client (comptable uniquement)"),
    statut: StatutFacture | None = Query(None, description="Filtrer par statut"),
    start_date: date | None = Query(None, description="Date début"),
    end_date: date | None = Query(None, description="Date fin"),
    search: str | None = Query(None, description="Recherche par nom fournisseur"),
    limit: int = Query(50, ge=1, le=200, description="Taille de la page"),
    offset: int = Query(0, ge=0, description="Nombre de factures à sauter"),
    tri: Literal["recent", "risque"] = Query(
        "recent", description="Ordre : 'recent' (plus récentes) ou 'risque' (plus risquées d'abord)"
    ),
) -> Sequence[FactureListItem]:
    cabinet_id = uuid.UUID(current_user.cabinet_id)

    # Règle : un client ne voit QUE ses propres factures
    if current_user.role == Role.CLIENT:
        target_client_id = uuid.UUID(current_user.sub)
    else:
        target_client_id = client_id

    factures, total = await facture_service.list_factures(
        cabinet_id=cabinet_id,
        client_id=target_client_id,
        statut=statut,
        start_date=start_date,
        end_date=end_date,
        search=search,
        limit=limit,
        offset=offset,
        tri=tri,
    )
    # Nombre total de factures (toutes pages) pour la pagination côté front
    response.headers["X-Total-Count"] = str(total)
    return [FactureListItem.model_validate(f) for f in factures]


@router.get(
    "/stats",
    summary="Compteurs du tableau de bord (par statut, total validé, reçues aujourd'hui)",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE, Role.CLIENT)],
)
async def factures_stats(
    current_user: CurrentUser,
    facture_service: Annotated[FactureService, Depends(get_facture_service)],
) -> dict:
    client_id = uuid.UUID(current_user.sub) if current_user.role == Role.CLIENT else None
    return await facture_service.stats(uuid.UUID(current_user.cabinet_id), client_id)


@router.get(
    "/{facture_id}",
    response_model=FactureRead,
    summary="Détail complet d'une facture avec justificatif et lignes",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE, Role.CLIENT)],
)
async def get_facture(
    facture_id: uuid.UUID,
    current_user: CurrentUser,
    facture_service: Annotated[FactureService, Depends(get_facture_service)],
) -> FactureRead:
    cabinet_id = uuid.UUID(current_user.cabinet_id)
    target_client_id = uuid.UUID(current_user.sub) if current_user.role == Role.CLIENT else None

    return await facture_service.get_facture(
        facture_id=facture_id,
        cabinet_id=cabinet_id,
        client_id=target_client_id,
    )


@router.put(
    "/{facture_id}",
    response_model=FactureRead,
    summary="Corriger les informations extraites d'une facture",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE)],
)
async def correct_facture(
    facture_id: uuid.UUID,
    data: FactureCorrectionRequest,
    current_user: CurrentUser,
    facture_service: Annotated[FactureService, Depends(get_facture_service)],
) -> FactureRead:
    return await facture_service.correct_facture(
        facture_id=facture_id,
        cabinet_id=uuid.UUID(current_user.cabinet_id),
        user_id=uuid.UUID(current_user.sub),
        data=data,
    )


@router.post(
    "/{facture_id}/relancer",
    response_model=FactureRead,
    summary="Relancer l'OCR et l'extraction d'une facture en échec",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE)],
)
async def retry_facture(
    facture_id: uuid.UUID,
    current_user: CurrentUser,
    facture_service: Annotated[FactureService, Depends(get_facture_service)],
) -> FactureRead:
    return await facture_service.retry_processing(
        facture_id=facture_id,
        cabinet_id=uuid.UUID(current_user.cabinet_id),
        user_id=uuid.UUID(current_user.sub),
    )


@router.post(
    "/{facture_id}/valider",
    response_model=FactureRead,
    summary="Valider ou rejeter une facture (Action comptable)",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE)],
)
async def validate_facture(
    facture_id: uuid.UUID,
    data: FactureValidationRequest,
    current_user: CurrentUser,
    facture_service: Annotated[FactureService, Depends(get_facture_service)],
) -> FactureRead:
    return await facture_service.validate_or_reject(
        facture_id=facture_id,
        cabinet_id=uuid.UUID(current_user.cabinet_id),
        user_id=uuid.UUID(current_user.sub),
        data=data,
    )


@router.get(
    "/export/download",
    summary="Exporter les écritures des factures (CSV / JSON)",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE)],
)
async def export_factures(
    current_user: CurrentUser,
    facture_service: Annotated[FactureService, Depends(get_facture_service)],
    format: str = Query("csv", description="csv, json ou journal (journal des achats PCGNM)"),
    client_id: uuid.UUID | None = Query(None),
    statut: StatutFacture | None = Query(None),
) -> Response:
    content, media_type = await facture_service.export(
        cabinet_id=uuid.UUID(current_user.cabinet_id),
        format_type=format,
        client_id=client_id,
        statut=statut,
    )
    ext = "json" if format.lower() == "json" else "csv"
    headers = {"Content-Disposition": f"attachment; filename=export_factures.{ext}"}
    return Response(content=content, media_type=media_type, headers=headers)


@router.get(
    "/{facture_id}/raw",
    summary="Télécharger l'image brute de la facture (authentifié)",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE, Role.CLIENT)],
)
async def get_raw_file(
    facture_id: uuid.UUID,
    current_user: CurrentUser,
    facture_service: Annotated[FactureService, Depends(get_facture_service)],
    storage: Annotated[StorageService, Depends(get_storage_service)],
) -> Response:
    # Contrôle d'accès : même cabinet, et un client ne voit que ses propres pièces
    target_client_id = uuid.UUID(current_user.sub) if current_user.role == Role.CLIENT else None
    facture = await facture_service.get_facture(
        facture_id=facture_id,
        cabinet_id=uuid.UUID(current_user.cabinet_id),
        client_id=target_client_id,
    )
    data = await storage.get_file_content(facture.storage_path)
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fichier image introuvable",
        )
    return Response(
        content=data,
        media_type=facture.mime_type or "image/jpeg",
        # Le navigateur ne doit ni deviner le type ni exécuter quoi que ce soit dans la pièce
        headers={
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "Cache-Control": "private, no-store",
        },
    )
