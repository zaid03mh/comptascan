"""Pydantic schemas for User."""

from __future__ import annotations

import uuid
from datetime import datetime

from app.models.user import StatutCompte
from pydantic import BaseModel, ConfigDict, EmailStr
from shared.security import Role


class UserBase(BaseModel):
    email: EmailStr
    cabinet_id: uuid.UUID
    role: Role = Role.CLIENT
    nom: str | None = None
    prenom: str | None = None


class UserCreate(UserBase):
    password: str


class UserRead(UserBase):
    id: uuid.UUID
    statut: StatutCompte
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserUpdate(BaseModel):
    nom: str | None = None
    prenom: str | None = None
    statut: StatutCompte | None = None

