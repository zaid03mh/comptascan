"""Motif d'échec du traitement automatique d'une facture

Revision ID: 003_motif_echec
Revises: 002_client_access
Create Date: 2026-12-15 10:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "003_motif_echec"
down_revision: Union[str, None] = "002_client_access"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("factures", sa.Column("motif_echec", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("factures", "motif_echec")
