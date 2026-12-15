"""Filet de sécurité : aucune facture ne reste bloquée « reçue » sans que personne le sache."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models.audit_log import AuditLog
from app.models.facture import Facture, StatutFacture
from shared.logging import get_logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)


async def mark_stuck_invoices(session: AsyncSession, older_than_minutes: int) -> int:
    """Passe en ECHEC_EXTRACTION les factures en traitement depuis trop longtemps.

    Couvre les cas qu'aucun message ne signale (worker arrêté, file perdue…). Si le
    traitement aboutit finalement, l'extraction tardive met quand même la facture à jour.
    """
    limit = datetime.now(timezone.utc) - timedelta(minutes=older_than_minutes)
    stuck = (
        await session.execute(
            select(Facture).where(
                Facture.statut.in_((StatutFacture.RECUE, StatutFacture.OCR_EN_COURS)),
                Facture.updated_at < limit,
            )
        )
    ).scalars().all()

    motif = (
        f"Traitement automatique sans réponse depuis plus de {older_than_minutes} minutes : "
        "relancez-le ou saisissez la facture manuellement."
    )
    for facture in stuck:
        facture.statut = StatutFacture.ECHEC_EXTRACTION
        facture.motif_echec = motif
        session.add(
            AuditLog(
                cabinet_id=facture.cabinet_id,
                facture_id=facture.id,
                user_id=None,
                action="ECHEC_TRAITEMENT",
                details=motif,
            )
        )
    if stuck:
        await session.commit()
        logger.warning("stuck_invoices_marked_failed", count=len(stuck))
    return len(stuck)
