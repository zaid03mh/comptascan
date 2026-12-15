"""Commandes d'exploitation d'invoice-service.

Purge des factures rejetées depuis plus de N jours (simulation par défaut) :
    docker compose exec invoice-service python -m app.cli purger-rejetees --jours 180
    docker compose exec invoice-service python -m app.cli purger-rejetees --jours 180 --confirmer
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


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="commande", required=True)
    purge = sub.add_parser("purger-rejetees", help="Supprimer les factures rejetées anciennes")
    purge.add_argument("--jours", type=int, default=180)
    purge.add_argument("--confirmer", action="store_true", help="Supprimer réellement")
    args = parser.parse_args()
    if args.commande == "purger-rejetees":
        if args.jours < 30:
            parser.error("--jours doit être d'au moins 30")
        asyncio.run(_purger(args.jours, args.confirmer))


if __name__ == "__main__":
    main()
