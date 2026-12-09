"""SQLAlchemy model for Cabinet."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, List

from app.core.database import Base
from sqlalchemy import DateTime, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.models.client import Client
    from app.models.comptable import Comptable


class Cabinet(Base):
    __tablename__ = "cabinets"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    nom: Mapped[str] = mapped_column(String(200), nullable=False)
    siren: Mapped[str | None] = mapped_column(String(9), nullable=True, index=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    telephone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    adresse: Mapped[str | None] = mapped_column(String(255), nullable=True)
    code_postal: Mapped[str | None] = mapped_column(String(10), nullable=True)
    ville: Mapped[str | None] = mapped_column(String(100), nullable=True)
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

    comptables: Mapped[List[Comptable]] = relationship(
        "Comptable",
        back_populates="cabinet",
        cascade="all, delete-orphan",
    )
    clients: Mapped[List[Client]] = relationship(
        "Client",
        back_populates="cabinet",
        cascade="all, delete-orphan",
    )

