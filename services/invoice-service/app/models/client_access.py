"""Projection locale du statut d'accès des clients (alimentée par client.status_changed)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.core.database import Base
from sqlalchemy import DateTime, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column


class ClientAccess(Base):
    __tablename__ = "client_access"

    client_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    cabinet_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    statut: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIF")
    # Compte utilisateur du comptable affecté (sub du JWT) ; None = visible par tout le cabinet
    comptable_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
