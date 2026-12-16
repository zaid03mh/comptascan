"""Score de risque des factures (tri de la file de validation)

Revision ID: 006_risque
Revises: 005_regles_metier
Create Date: 2026-12-16 10:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "006_risque"
down_revision: Union[str, None] = "005_regles_metier"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("factures", sa.Column("risque_score", sa.Integer(), nullable=True))
    op.add_column("factures", sa.Column("risque_motifs", sa.JSON(), nullable=True))
    op.create_index("ix_factures_cabinet_risque", "factures", ["cabinet_id", "risque_score"])


def downgrade() -> None:
    op.drop_index("ix_factures_cabinet_risque", table_name="factures")
    op.drop_column("factures", "risque_motifs")
    op.drop_column("factures", "risque_score")
