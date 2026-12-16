"""SQLAlchemy model for Facture."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from enum import StrEnum
from typing import TYPE_CHECKING, List

from app.core.database import Base
from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    JSON,
    Float,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.models.audit_log import AuditLog
    from app.models.extraction import Extraction
    from app.models.ligne_facture import LigneFacture


class StatutFacture(StrEnum):
    RECUE = "RECUE"
    OCR_EN_COURS = "OCR_EN_COURS"
    A_VALIDER = "A_VALIDER"
    VALIDEE = "VALIDEE"
    REJETEE = "REJETEE"
    ECHEC_EXTRACTION = "ECHEC_EXTRACTION"


class Facture(Base):
    __tablename__ = "factures"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    cabinet_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        nullable=False,
        index=True,
    )
    client_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        nullable=False,
        index=True,
    )
    statut: Mapped[StatutFacture] = mapped_column(
        Enum(StatutFacture, name="statut_facture", native_enum=False),
        nullable=False,
        default=StatutFacture.RECUE,
        index=True,
    )
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), default="image/jpeg", nullable=False)

    # Données comptables (extraites ou corrigées)
    fournisseur: Mapped[str | None] = mapped_column(String(200), nullable=True, index=True)
    numero_facture: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    date_facture: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    date_echeance: Mapped[date | None] = mapped_column(Date, nullable=True)
    montant_ht: Mapped[float | None] = mapped_column(Float, nullable=True)
    montant_tva: Mapped[float | None] = mapped_column(Float, nullable=True)
    montant_ttc: Mapped[float | None] = mapped_column(Float, nullable=True)
    devise: Mapped[str] = mapped_column(String(10), default="MAD", nullable=False)
    categorie: Mapped[str | None] = mapped_column(String(100), nullable=True)
    mode_paiement: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Validation comptable
    validee_par: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    validee_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    motif_rejet: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Pourquoi l'OCR ou l'extraction a échoué (affiché au comptable)
    motif_echec: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Autre facture du même client, même fournisseur et même numéro (doublon probable)
    doublon_de: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    # Score de risque 0-100 (app/services/risk.py) et ses motifs, pour trier la file de validation
    risque_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    risque_motifs: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    extractions: Mapped[List[Extraction]] = relationship(
        "Extraction",
        back_populates="facture",
        cascade="all, delete-orphan",
    )
    lignes: Mapped[List[LigneFacture]] = relationship(
        "LigneFacture",
        back_populates="facture",
        cascade="all, delete-orphan",
    )
    audit_logs: Mapped[List[AuditLog]] = relationship(
        "AuditLog",
        back_populates="facture",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_factures_cabinet_client", "cabinet_id", "client_id"),
        Index("ix_factures_cabinet_date", "cabinet_id", "date_facture"),
        Index("ix_factures_cabinet_statut", "cabinet_id", "statut"),
        Index("ix_factures_cabinet_risque", "cabinet_id", "risque_score"),
    )

