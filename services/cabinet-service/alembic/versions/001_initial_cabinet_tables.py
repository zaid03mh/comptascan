"""Initial cabinet tables (cabinets, comptables, clients)

Revision ID: 001_initial_cabinet
Revises: 
Create Date: 2026-11-12 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001_initial_cabinet"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # cabinets table
    op.create_table(
        "cabinets",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nom", sa.String(length=200), nullable=False),
        sa.Column("siren", sa.String(length=9), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("telephone", sa.String(length=50), nullable=True),
        sa.Column("adresse", sa.String(length=255), nullable=True),
        sa.Column("code_postal", sa.String(length=10), nullable=True),
        sa.Column("ville", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cabinets_siren", "cabinets", ["siren"], unique=False)

    # comptables table
    op.create_table(
        "comptables",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cabinet_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("nom", sa.String(length=100), nullable=False),
        sa.Column("prenom", sa.String(length=100), nullable=False),
        sa.Column("telephone", sa.String(length=50), nullable=True),
        sa.Column("role", sa.String(length=50), nullable=False),
        sa.Column("actif", sa.Boolean(), nullable=False, default=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["cabinet_id"], ["cabinets.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_comptables_cabinet_id", "comptables", ["cabinet_id"], unique=False)
    op.create_index("ix_comptables_user_id", "comptables", ["user_id"], unique=True)
    op.create_index("ix_comptables_email", "comptables", ["email"], unique=False)
    op.create_index("ix_comptables_cabinet_email", "comptables", ["cabinet_id", "email"], unique=False)

    # clients table
    op.create_table(
        "clients",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cabinet_id", sa.Uuid(), nullable=False),
        sa.Column("comptable_affecte_id", sa.Uuid(), nullable=True),
        sa.Column("nom", sa.String(length=200), nullable=False),
        sa.Column("siren", sa.String(length=9), nullable=True),
        sa.Column("forme_juridique", sa.String(length=50), nullable=True),
        sa.Column("email_contact", sa.String(length=255), nullable=False),
        sa.Column("telephone", sa.String(length=50), nullable=True),
        sa.Column("adresse", sa.String(length=255), nullable=True),
        sa.Column("code_postal", sa.String(length=10), nullable=True),
        sa.Column("ville", sa.String(length=100), nullable=True),
        sa.Column("statut", sa.String(length=50), nullable=False),
        sa.Column("motif_suspension", sa.Text(), nullable=True),
        sa.Column("suspended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["cabinet_id"], ["cabinets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["comptable_affecte_id"], ["comptables.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_clients_cabinet_id", "clients", ["cabinet_id"], unique=False)
    op.create_index("ix_clients_comptable_affecte_id", "clients", ["comptable_affecte_id"], unique=False)
    op.create_index("ix_clients_siren", "clients", ["siren"], unique=False)
    op.create_index("ix_clients_email_contact", "clients", ["email_contact"], unique=False)
    op.create_index("ix_clients_statut", "clients", ["statut"], unique=False)
    op.create_index("ix_clients_cabinet_statut", "clients", ["cabinet_id", "statut"], unique=False)
    op.create_index("ix_clients_cabinet_email", "clients", ["cabinet_id", "email_contact"], unique=False)


def downgrade() -> None:
    op.drop_table("clients")
    op.drop_table("comptables")
    op.drop_table("cabinets")

