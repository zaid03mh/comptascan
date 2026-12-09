"""Pydantic schemas for Comptable."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr
from shared.security import Role


class ComptableBase(BaseModel):
    cabinet_id: uuid.UUID
    email: EmailStr
    nom: str
    prenom: str
    telephone: str | None = None
    role: Role = Role.COMPTABLE


class ComptableCreate(ComptableBase):
    # Le cabinet est déduit du JWT : la valeur envoyée par le front est ignorée.
    cabinet_id: uuid.UUID | None = None
    user_id: uuid.UUID


class ComptableRead(ComptableBase):
    id: uuid.UUID
    user_id: uuid.UUID
    actif: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ComptableUpdate(BaseModel):
    nom: str | None = None
    prenom: str | None = None
    telephone: str | None = None
    role: Role | None = None
    actif: bool | None = None

