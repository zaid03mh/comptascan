"""Conservation des données (loi 09-08, CNDP) : on ne garde pas plus que nécessaire.

- Factures validées : pièces comptables, conservées 10 ans (art. 22 du Code de commerce) :
  jamais purgées ici.
- Factures rejetées : pas des pièces comptables ; image et données supprimées après
  ``jours`` jours (le motif du rejet a eu le temps d'être traité).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models.facture import Facture, StatutFacture
from app.services.storage_service import StorageService
from shared.logging import get_logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)


async def purge_rejected(
    session: AsyncSession, storage: StorageService, jours: int, dry_run: bool = True
) -> int:
    limite = datetime.now(timezone.utc) - timedelta(days=jours)
    factures = (
        await session.execute(
            select(Facture).where(Facture.statut == StatutFacture.REJETEE, Facture.updated_at < limite)
        )
    ).scalars().all()
    if dry_run:
        return len(factures)
    for facture in factures:
        await storage.delete_file(facture.storage_path)
        await session.delete(facture)  # lignes, extractions et audit supprimés en cascade
    await session.commit()
    logger.info("rejected_invoices_purged", count=len(factures), older_than_days=jours)
    return len(factures)
