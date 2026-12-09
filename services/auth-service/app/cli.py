"""Commandes d'administration de auth-service.

Création du premier administrateur d'un cabinet (aucun compte n'existe au départ) :

    docker compose exec auth-service python -m app.cli create-admin \\
        --cabinet-id <uuid du cabinet> --email admin@cabinet.fr --nom Martin --prenom Claire

Le mot de passe est demandé de façon interactive (ou lu dans ADMIN_PASSWORD).
"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import os
import sys
import uuid

import app.core.database as db_module
from app.models.user import StatutCompte, User
from app.repositories.user_repository import UserRepository
from app.services.password import hash_password
from shared.security import Role


async def create_admin(cabinet_id: uuid.UUID, email: str, password: str, nom: str | None, prenom: str | None) -> None:
    async with db_module.async_session_maker() as session:
        repo = UserRepository(session)
        email = email.strip().lower()
        if await repo.get_by_email(email):
            print(f"Un compte existe déjà pour {email}.", file=sys.stderr)
            raise SystemExit(1)
        user = await repo.create(
            User(
                cabinet_id=cabinet_id,
                email=email,
                role=Role.ADMIN_CABINET,
                statut=StatutCompte.ACTIF,
                nom=nom,
                prenom=prenom,
                hashed_password=hash_password(password),
            )
        )
        print(f"Administrateur créé : {user.email} (id {user.id})")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    admin = sub.add_parser("create-admin", help="Créer l'administrateur d'un cabinet")
    admin.add_argument("--cabinet-id", required=True, type=uuid.UUID)
    admin.add_argument("--email", required=True)
    admin.add_argument("--nom")
    admin.add_argument("--prenom")
    args = parser.parse_args()

    password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Mot de passe (8 caractères min.) : ")
    if len(password) < 8:
        print("Le mot de passe doit contenir au moins 8 caractères.", file=sys.stderr)
        raise SystemExit(1)

    asyncio.run(create_admin(args.cabinet_id, args.email, password, args.nom, args.prenom))


if __name__ == "__main__":
    main()
