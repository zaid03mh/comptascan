"""Facture business logic service."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Sequence

from app.events.publisher import enqueue_invoice_uploaded
from app.models.audit_log import AuditLog
from app.models.facture import Facture, StatutFacture
from app.repositories.facture_repository import FactureRepository
from app.schemas.facture import (
    FactureCorrectionRequest,
    FactureRead,
    FactureUploadResponse,
    FactureValidationRequest,
)
from app.core.config import settings
from app.services.cabinet_client import fetch_client_statut
from app.services.export_service import ExportService
from app.services.risk import evaluer_et_enregistrer
from app.services.storage_service import StorageService
from app.services.upload_validation import read_validated_upload
from fastapi import HTTPException, UploadFile, status
from shared.logging import get_logger

logger = get_logger(__name__)


def _ensure_not_locked(facture: Facture) -> None:
    """Une facture validée est passée en comptabilité : elle n'est plus modifiable."""
    if facture.statut == StatutFacture.VALIDEE:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Facture validée : elle est verrouillée et ne peut plus être modifiée",
        )


class FactureService:
    def __init__(
        self,
        facture_repo: FactureRepository,
        storage_service: StorageService,
    ) -> None:
        self.facture_repo = facture_repo
        self.storage = storage_service

    async def ensure_client_can_upload(self, client_id: uuid.UUID) -> None:
        """Refuse l'envoi si l'accès du client a été suspendu ou révoqué par le cabinet."""
        access = await self.facture_repo.get_client_access(client_id)
        if access is not None and access.statut != "ACTIF":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Accès suspendu : contactez votre cabinet comptable pour envoyer de nouvelles pièces.",
            )

    async def ensure_client_in_cabinet(
        self,
        client_id: uuid.UUID,
        cabinet_id: uuid.UUID,
        bearer_token: str,
    ) -> None:
        """Vérifie que le dossier client appartient au cabinet du collaborateur qui téléverse."""
        not_found = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client introuvable dans ce cabinet",
        )
        access = await self.facture_repo.get_client_access(client_id)
        if access is not None:
            if access.cabinet_id != cabinet_id:
                raise not_found
            return

        # Pas encore de projection locale (client créé avant sa publication) : cabinet-service tranche
        statut = await fetch_client_statut(client_id, bearer_token)
        if statut is None:
            raise not_found
        await self.facture_repo.set_client_access(client_id, cabinet_id, statut)

    async def upload_facture(
        self,
        file: UploadFile,
        cabinet_id: uuid.UUID,
        client_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> FactureUploadResponse:
        await self.ensure_client_can_upload(client_id)
        content, kind = await read_validated_upload(file, settings.MAX_UPLOAD_MB * 1024 * 1024)

        facture_id = uuid.uuid4()
        # Nom de fichier d'origine conservé pour l'affichage seulement (tronqué, sans chemin)
        original_name = (file.filename or "facture").replace("\\", "/").rsplit("/", 1)[-1][:255]
        storage_path = self.storage.build_object_key(
            cabinet_id=cabinet_id,
            client_id=client_id,
            facture_id=facture_id,
            extension=kind.extension,
        )

        await self.storage.upload_file(
            storage_path=storage_path,
            content=content,
            mime_type=kind.mime_type,
        )

        facture = Facture(
            id=facture_id,
            cabinet_id=cabinet_id,
            client_id=client_id,
            statut=StatutFacture.RECUE,
            storage_path=storage_path,
            filename=original_name,
            mime_type=kind.mime_type,
        )
        # Facture, trace d'audit et événement dans UNE transaction : si l'un échoue,
        # rien n'est enregistré ; si tout passe, l'OCR sera forcément déclenché.
        session = self.facture_repo.session
        session.add(
            AuditLog(
                cabinet_id=cabinet_id,
                facture_id=facture_id,
                user_id=user_id,
                action="UPLOAD",
                details=f"Fichier téléversé : {original_name}",
            )
        )
        enqueue_invoice_uploaded(
            session,
            invoice_id=facture_id,
            cabinet_id=cabinet_id,
            client_id=client_id,
            storage_path=storage_path,
        )
        saved = await self.facture_repo.create(facture)

        logger.info(
            "facture_uploaded",
            facture_id=str(facture_id),
            cabinet_id=str(cabinet_id),
            client_id=str(client_id),
        )

        return FactureUploadResponse.model_validate(saved)

    async def get_facture(
        self,
        facture_id: uuid.UUID,
        cabinet_id: uuid.UUID,
        client_id: uuid.UUID | None = None,
    ) -> FactureRead:
        facture = await self.facture_repo.get_by_id_and_cabinet(facture_id, cabinet_id)
        if not facture:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Facture introuvable",
            )

        # Si le demandeur est un client, il ne peut voir que ses propres factures
        if client_id is not None and facture.client_id != client_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Facture introuvable pour ce client",
            )

        signed_url = await self.storage.get_presigned_url(facture.id)

        data = FactureRead.model_validate(facture)
        data.image_url = signed_url
        return data

    async def list_factures(
        self,
        cabinet_id: uuid.UUID,
        client_id: uuid.UUID | None = None,
        statut: StatutFacture | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
        tri: str = "recent",
    ) -> tuple[Sequence[Facture], int]:
        """Une page de factures et le nombre total correspondant aux filtres."""
        filters = dict(client_id=client_id, statut=statut, start_date=start_date, end_date=end_date, search=search)
        factures = await self.facture_repo.list_factures(
            cabinet_id=cabinet_id, limit=limit, offset=offset, tri=tri, **filters
        )
        total = await self.facture_repo.count_factures(cabinet_id, **filters)
        return factures, total

    async def stats(self, cabinet_id: uuid.UUID, client_id: uuid.UUID | None = None) -> dict:
        return await self.facture_repo.stats(cabinet_id, client_id)

    async def correct_facture(
        self,
        facture_id: uuid.UUID,
        cabinet_id: uuid.UUID,
        user_id: uuid.UUID,
        data: FactureCorrectionRequest,
    ) -> FactureRead:
        facture = await self.facture_repo.get_by_id_and_cabinet(facture_id, cabinet_id)
        if not facture:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Facture introuvable",
            )

        _ensure_not_locked(facture)

        update_fields = data.model_dump(exclude_unset=True, exclude={"lignes"})
        for key, value in update_fields.items():
            setattr(facture, key, value)

        # Le comptable prend la main : une extraction tardive n'écrasera pas sa saisie
        if facture.statut in (StatutFacture.RECUE, StatutFacture.OCR_EN_COURS, StatutFacture.ECHEC_EXTRACTION):
            facture.statut = StatutFacture.A_VALIDER
            facture.motif_echec = None

        doublon = await self.facture_repo.find_duplicate(facture)
        facture.doublon_de = doublon.id if doublon else None
        # Les montants ont pu changer : le risque est recalculé (confiance de la dernière extraction)
        await evaluer_et_enregistrer(self.facture_repo.session, facture)

        if data.lignes is not None:
            await self.facture_repo.replace_lignes(
                facture_id=facture.id,
                cabinet_id=cabinet_id,
                lignes_data=[ligne.model_dump() for ligne in data.lignes],
            )

        await self.facture_repo.update(facture)

        await self.facture_repo.add_audit_log(
            AuditLog(
                cabinet_id=cabinet_id,
                facture_id=facture_id,
                user_id=user_id,
                action="MODIFICATION",
                details="Données de facture modifiées",
            )
        )

        return await self.get_facture(facture_id, cabinet_id)

    async def retry_processing(
        self,
        facture_id: uuid.UUID,
        cabinet_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> FactureRead:
        """Relance l'OCR et l'extraction d'une facture en échec."""
        facture = await self.facture_repo.get_by_id_and_cabinet(facture_id, cabinet_id)
        if not facture:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Facture introuvable")
        if facture.statut != StatutFacture.ECHEC_EXTRACTION:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Seule une facture en échec de traitement peut être relancée",
            )

        session = self.facture_repo.session
        facture.statut = StatutFacture.RECUE
        facture.motif_echec = None
        session.add(
            AuditLog(
                cabinet_id=cabinet_id,
                facture_id=facture.id,
                user_id=user_id,
                action="RELANCE",
                details="Traitement automatique relancé",
            )
        )
        enqueue_invoice_uploaded(
            session,
            invoice_id=facture.id,
            cabinet_id=cabinet_id,
            client_id=facture.client_id,
            storage_path=facture.storage_path,
        )
        await self.facture_repo.update(facture)
        return await self.get_facture(facture.id, cabinet_id)

    async def validate_or_reject(
        self,
        facture_id: uuid.UUID,
        cabinet_id: uuid.UUID,
        user_id: uuid.UUID,
        data: FactureValidationRequest,
    ) -> FactureRead:
        facture = await self.facture_repo.get_by_id_and_cabinet(facture_id, cabinet_id)
        if not facture:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Facture introuvable",
            )

        _ensure_not_locked(facture)

        action = data.action.strip().upper()
        if action == "VALIDER":
            if facture.statut in (StatutFacture.RECUE, StatutFacture.OCR_EN_COURS):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Facture encore en cours de lecture : attendez la fin du traitement ou saisissez-la",
                )
            if facture.montant_ttc is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Le montant TTC est obligatoire pour valider une facture",
                )
            doublon = await self.facture_repo.find_duplicate(facture)
            if doublon is not None and doublon.statut == StatutFacture.VALIDEE:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Doublon : la facture {facture.numero_facture} de {facture.fournisseur} "
                        "a déjà été validée pour ce client"
                    ),
                )
            facture.statut = StatutFacture.VALIDEE
            facture.validee_par = user_id
            facture.validee_le = datetime.now(timezone.utc)
            facture.motif_rejet = None
            log_action = "VALIDATION"
            log_details = "Facture validée par le comptable"
        elif action == "REJETER":
            facture.statut = StatutFacture.REJETEE
            facture.motif_rejet = data.motif_rejet
            facture.validee_par = user_id
            facture.validee_le = datetime.now(timezone.utc)
            log_action = "REJET"
            log_details = f"Facture rejetée : {data.motif_rejet or 'Aucun motif'}"
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Action inconnue. Valeurs attendues : VALIDER ou REJETER",
            )

        await self.facture_repo.update(facture)

        await self.facture_repo.add_audit_log(
            AuditLog(
                cabinet_id=cabinet_id,
                facture_id=facture_id,
                user_id=user_id,
                action=log_action,
                details=log_details,
            )
        )

        logger.info(
            "facture_status_updated",
            facture_id=str(facture_id),
            action=action,
            statut=facture.statut,
        )

        return await self.get_facture(facture_id, cabinet_id)

    async def export(
        self,
        cabinet_id: uuid.UUID,
        format_type: str = "csv",
        client_id: uuid.UUID | None = None,
        statut: StatutFacture | None = None,
    ) -> tuple[str, str]:
        factures = await self.facture_repo.list_factures(
            cabinet_id=cabinet_id,
            client_id=client_id,
            statut=statut,
        )
        if format_type.lower() == "json":
            return ExportService.export_json(factures), "application/json"
        if format_type.lower() == "journal":
            return ExportService.export_journal_achats(factures), "text/csv"
        return ExportService.export_csv(factures), "text/csv"

