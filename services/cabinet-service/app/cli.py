"""Commandes d'administration de cabinet-service.

Création d'un cabinet (à faire avant de créer son administrateur dans auth-service) :

    docker compose exec cabinet-service python -m app.cli create-cabinet \\
        --nom "Cabinet Martin" --email contact@cabinet-martin.ma --ville Casablanca

Affiche l'identifiant du cabinet, à passer à ``auth-service`` (``create-admin --cabinet-id``).
"""

from __future__ import annotations

import argparse
import asyncio

import app.core.database as db_module
from app.repositories.cabinet_repository import CabinetRepository
from app.schemas.cabinet import CabinetCreate
from app.services.cabinet_service import CabinetService


async def create_cabinet(data: CabinetCreate) -> None:
    async with db_module.async_session_maker() as session:
        cabinet = await CabinetService(CabinetRepository(session)).create_cabinet(data)
        print(f"Cabinet créé : {cabinet.nom}")
        print(f"CABINET_ID={cabinet.id}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    cab = sub.add_parser("create-cabinet", help="Créer un cabinet comptable")
    cab.add_argument("--nom", required=True)
    cab.add_argument("--email", required=True)
    cab.add_argument("--ice", help="ICE, 15 chiffres")
    cab.add_argument("--identifiant-fiscal")
    cab.add_argument("--registre-commerce")
    cab.add_argument("--telephone")
    cab.add_argument("--adresse")
    cab.add_argument("--code-postal")
    cab.add_argument("--ville")
    args = parser.parse_args()

    data = CabinetCreate(
        nom=args.nom,
        email=args.email,
        ice=args.ice,
        identifiant_fiscal=args.identifiant_fiscal,
        registre_commerce=args.registre_commerce,
        telephone=args.telephone,
        adresse=args.adresse,
        code_postal=args.code_postal,
        ville=args.ville,
    )
    asyncio.run(create_cabinet(data))


if __name__ == "__main__":
    main()
