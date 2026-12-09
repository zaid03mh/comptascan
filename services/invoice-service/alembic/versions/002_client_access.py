"""Table client_access (statut d'accès des clients, alimenté par RabbitMQ)

Revision ID: 002_client_access
Revises: 001_initial_invoice
Create Date: 2026-11-18 16:30:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002_client_access"
down_revision: Union[str, None] = "001_initial_invoice"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "client_access",
        sa.Column("client_id", sa.Uuid(), nullable=False),
        sa.Column("cabinet_id", sa.Uuid(), nullable=False),
        sa.Column("statut", sa.String(length=20), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("client_id"),
    )
    op.create_index("ix_client_access_cabinet_id", "client_access", ["cabinet_id"])


def downgrade() -> None:
    op.drop_index("ix_client_access_cabinet_id", table_name="client_access")
    op.drop_table("client_access")
