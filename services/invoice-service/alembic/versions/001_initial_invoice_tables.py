"""Initial invoice tables (factures, extractions, lignes_factures, audit_logs)

Revision ID: 001_initial_invoice
Revises: 
Create Date: 2026-11-13 11:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001_initial_invoice"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # factures table
    op.create_table(
        "factures",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cabinet_id", sa.Uuid(), nullable=False),
        sa.Column("client_id", sa.Uuid(), nullable=False),
        sa.Column("statut", sa.String(length=50), nullable=False),
        sa.Column("storage_path", sa.String(length=500), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("fournisseur", sa.String(length=200), nullable=True),
        sa.Column("numero_facture", sa.String(length=100), nullable=True),
        sa.Column("date_facture", sa.Date(), nullable=True),
        sa.Column("date_echeance", sa.Date(), nullable=True),
        sa.Column("montant_ht", sa.Float(), nullable=True),
        sa.Column("montant_tva", sa.Float(), nullable=True),
        sa.Column("montant_ttc", sa.Float(), nullable=True),
        sa.Column("devise", sa.String(length=10), nullable=False, default="EUR"),
        sa.Column("categorie", sa.String(length=100), nullable=True),
        sa.Column("mode_paiement", sa.String(length=50), nullable=True),
        sa.Column("validee_par", sa.Uuid(), nullable=True),
        sa.Column("validee_le", sa.DateTime(timezone=True), nullable=True),
        sa.Column("motif_rejet", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_factures_cabinet_id", "factures", ["cabinet_id"], unique=False)
    op.create_index("ix_factures_client_id", "factures", ["client_id"], unique=False)
    op.create_index("ix_factures_statut", "factures", ["statut"], unique=False)
    op.create_index("ix_factures_cabinet_client", "factures", ["cabinet_id", "client_id"], unique=False)
    op.create_index("ix_factures_cabinet_date", "factures", ["cabinet_id", "date_facture"], unique=False)
    op.create_index("ix_factures_cabinet_statut", "factures", ["cabinet_id", "statut"], unique=False)

    # extractions table
    op.create_table(
        "extractions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cabinet_id", sa.Uuid(), nullable=False),
        sa.Column("facture_id", sa.Uuid(), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("donnees_extraites", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["facture_id"], ["factures.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_extractions_cabinet_id", "extractions", ["cabinet_id"], unique=False)
    op.create_index("ix_extractions_facture_id", "extractions", ["facture_id"], unique=False)
    op.create_index("ix_extractions_cabinet_facture", "extractions", ["cabinet_id", "facture_id"], unique=False)

    # lignes_factures table
    op.create_table(
        "lignes_factures",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cabinet_id", sa.Uuid(), nullable=False),
        sa.Column("facture_id", sa.Uuid(), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("quantite", sa.Float(), nullable=False, default=1.0),
        sa.Column("prix_unitaire_ht", sa.Float(), nullable=False),
        sa.Column("taux_tva", sa.Float(), nullable=False, default=20.0),
        sa.Column("montant_ttc", sa.Float(), nullable=False),
        sa.ForeignKeyConstraint(["facture_id"], ["factures.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_lignes_factures_cabinet_id", "lignes_factures", ["cabinet_id"], unique=False)
    op.create_index("ix_lignes_factures_facture_id", "lignes_factures", ["facture_id"], unique=False)
    op.create_index("ix_lignes_factures_cabinet_facture", "lignes_factures", ["cabinet_id", "facture_id"], unique=False)

    # audit_logs table
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cabinet_id", sa.Uuid(), nullable=False),
        sa.Column("facture_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("action", sa.String(length=50), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["facture_id"], ["factures.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_logs_cabinet_id", "audit_logs", ["cabinet_id"], unique=False)
    op.create_index("ix_audit_logs_facture_id", "audit_logs", ["facture_id"], unique=False)
    op.create_index("ix_audit_logs_cabinet_facture", "audit_logs", ["cabinet_id", "facture_id"], unique=False)


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("lignes_factures")
    op.drop_table("extractions")
    op.drop_table("factures")

