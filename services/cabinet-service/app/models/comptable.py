"""SQLAlchemy model for Comptable."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, List

from app.core.database import Base
from shared.security import Role
from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.models.cabinet import Cabinet
    from app.models.client import Client


class Comptable(Base):
    __tablename__ = "comptables"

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
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        unique=True,
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    nom: Mapped[str] = mapped_column(String(100), nullable=False)
    prenom: Mapped[str] = mapped_column(String(100), nullable=False)
    telephone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    role: Mapped[Role] = mapped_column(
        Enum(Role, name="comptable_role", native_enum=False),
        nullable=False,
        default=Role.COMPTABLE,
    )
    actif: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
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

    cabinet: Mapped[Cabinet] = relationship("Cabinet", back_populates="comptables")
    clients_geres: Mapped[List[Client]] = relationship(
        "Client",
        back_populates="comptable_affecte",
    )

    __table_args__ = (
        Index("ix_comptables_cabinet_email", "cabinet_id", "email"),
    )

