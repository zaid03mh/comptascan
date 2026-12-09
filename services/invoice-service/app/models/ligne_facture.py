"""SQLAlchemy model for LigneFacture."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from app.core.database import Base
from sqlalchemy import Float, ForeignKey, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.models.facture import Facture


class LigneFacture(Base):
    __tablename__ = "lignes_factures"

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
    facture_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("factures.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    quantite: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    prix_unitaire_ht: Mapped[float] = mapped_column(Float, nullable=False)
    taux_tva: Mapped[float] = mapped_column(Float, default=20.0, nullable=False)
    montant_ttc: Mapped[float] = mapped_column(Float, nullable=False)

    facture: Mapped[Facture] = relationship("Facture", back_populates="lignes")

    __table_args__ = (
        Index("ix_lignes_factures_cabinet_facture", "cabinet_id", "facture_id"),
    )

