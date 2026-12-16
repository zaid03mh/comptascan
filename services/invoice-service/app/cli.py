"""Commandes d'exploitation d'invoice-service.

Purge des factures rejetées depuis plus de N jours (simulation par défaut) :
    docker compose exec invoice-service python -m app.cli purger-rejetees --jours 180
    docker compose exec invoice-service python -m app.cli purger-rejetees --jours 180 --confirmer

Recalcul du score de risque des factures encore à traiter :
    docker compose exec invoice-service python -m app.cli recalculer-risques
"""

from __future__ import annotations

import argparse
import asyncio

from app.core import database as db_module
from app.services.retention import purge_rejected
from app.services.storage_service import StorageService


async def _purger(jours: int, confirmer: bool) -> None:
    async with db_module.async_session_maker() as session:
        count = await purge_rejected(session, StorageService(), jours, dry_run=not confirmer)
    if confirmer:
        print(f"{count} facture(s) rejetée(s) supprimée(s).")
    else:
        print(f"{count} facture(s) rejetée(s) seraient supprimées. Relancer avec --confirmer.")


async def _recalculer_risques() -> None:
    """Évalue les factures encore à traiter (utile après une mise à jour des règles)."""
    from sqlalchemy import select

    from app.models.facture import Facture, StatutFacture
    from app.services.risk import evaluer_et_enregistrer

    a_traiter = (StatutFacture.A_VALIDER, StatutFacture.ECHEC_EXTRACTION, StatutFacture.RECUE, StatutFacture.OCR_EN_COURS)
    async with db_module.async_session_maker() as session:
        factures = (await session.execute(select(Facture).where(Facture.statut.in_(a_traiter)))).scalars().all()
        for facture in factures:
            await evaluer_et_enregistrer(session, facture)
        await session.commit()
    print(f"{len(factures)} facture(s) réévaluée(s).")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="commande", required=True)
    purge = sub.add_parser("purger-rejetees", help="Supprimer les factures rejetées anciennes")
    purge.add_argument("--jours", type=int, default=180)
    purge.add_argument("--confirmer", action="store_true", help="Supprimer réellement")
    sub.add_parser("recalculer-risques", help="Recalculer le score de risque des factures non décidées")
    args = parser.parse_args()
    if args.commande == "recalculer-risques":
        asyncio.run(_recalculer_risques())
    elif args.commande == "purger-rejetees":
        if args.jours < 30:
            parser.error("--jours doit être d'au moins 30")
        asyncio.run(_purger(args.jours, args.confirmer))


if __name__ == "__main__":
    main()
