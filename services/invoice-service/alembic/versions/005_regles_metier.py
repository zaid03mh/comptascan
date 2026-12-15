"""Règles métier : comptable affecté au client, détection des doublons

Revision ID: 005_regles_metier
Revises: 004_outbox
Create Date: 2026-12-15 14:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "005_regles_metier"
down_revision: Union[str, None] = "004_outbox"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("client_access", sa.Column("comptable_user_id", sa.Uuid(), nullable=True))
    op.create_index("ix_client_access_comptable_user_id", "client_access", ["comptable_user_id"])
    op.add_column("factures", sa.Column("doublon_de", sa.Uuid(), nullable=True))


def downgrade() -> None:
    op.drop_column("factures", "doublon_de")
    op.drop_index("ix_client_access_comptable_user_id", table_name="client_access")
    op.drop_column("client_access", "comptable_user_id")
