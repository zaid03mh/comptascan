"""SQLAlchemy model for Client."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import StrEnum
from typing import TYPE_CHECKING

from app.core.database import Base
from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.models.cabinet import Cabinet
    from app.models.comptable import Comptable


class StatutClient(StrEnum):
    ACTIF = "ACTIF"
    SUSPENDU = "SUSPENDU"
    REVOQUE = "REVOQUE"


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    cabinet_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("cabinets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    comptable_affecte_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("comptables.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    nom: Mapped[str] = mapped_column(String(200), nullable=False)
    # Identifiants marocains : ICE (15 chiffres), identifiant fiscal (IF), registre du commerce (RC)
    ice: Mapped[str | None] = mapped_column(String(15), nullable=True, index=True)
    identifiant_fiscal: Mapped[str | None] = mapped_column(String(20), nullable=True)
    registre_commerce: Mapped[str | None] = mapped_column(String(50), nullable=True)
    forme_juridique: Mapped[str | None] = mapped_column(String(50), nullable=True)
    email_contact: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    telephone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    adresse: Mapped[str | None] = mapped_column(String(255), nullable=True)
    code_postal: Mapped[str | None] = mapped_column(String(10), nullable=True)
    ville: Mapped[str | None] = mapped_column(String(100), nullable=True)

    statut: Mapped[StatutClient] = mapped_column(
        Enum(StatutClient, name="statut_client", native_enum=False),
        nullable=False,
        default=StatutClient.ACTIF,
        index=True,
    )
    motif_suspension: Mapped[str | None] = mapped_column(Text, nullable=True)
    suspended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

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

    cabinet: Mapped[Cabinet] = relationship("Cabinet", back_populates="clients")
    comptable_affecte: Mapped[Comptable | None] = relationship(
        "Comptable",
        back_populates="clients_geres",
    )

    __table_args__ = (
        Index("ix_clients_cabinet_statut", "cabinet_id", "statut"),
        Index("ix_clients_cabinet_email", "cabinet_id", "email_contact"),
    )

