"""Identifiants d'entreprise marocains : ICE, IF, RC (remplacent le SIREN français)

Revision ID: 003_identifiants_maroc
Revises: 002_outbox
Create Date: 2026-12-15 12:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "003_identifiants_maroc"
down_revision: Union[str, None] = "002_outbox"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLES = ("cabinets", "clients")


def upgrade() -> None:
    for table in TABLES:
        op.drop_index(f"ix_{table}_siren", table_name=table)
        # Un SIREN saisi auparavant n'est pas un ICE valide : il n'est pas repris
        op.drop_column(table, "siren")
        op.add_column(table, sa.Column("ice", sa.String(length=15), nullable=True))
        op.add_column(table, sa.Column("identifiant_fiscal", sa.String(length=20), nullable=True))
        op.add_column(table, sa.Column("registre_commerce", sa.String(length=50), nullable=True))
        op.create_index(f"ix_{table}_ice", table, ["ice"], unique=False)


def downgrade() -> None:
    for table in TABLES:
        op.drop_index(f"ix_{table}_ice", table_name=table)
        op.drop_column(table, "registre_commerce")
        op.drop_column(table, "identifiant_fiscal")
        op.drop_column(table, "ice")
        op.add_column(table, sa.Column("siren", sa.String(length=9), nullable=True))
        op.create_index(f"ix_{table}_siren", table, ["siren"], unique=False)
