"""Pydantic schemas for Cabinet."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr


class CabinetBase(BaseModel):
    nom: str
    siren: str | None = None
    email: EmailStr
    telephone: str | None = None
    adresse: str | None = None
    code_postal: str | None = None
    ville: str | None = None


class CabinetCreate(CabinetBase):
    pass


class CabinetRead(CabinetBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CabinetUpdate(BaseModel):
    nom: str | None = None
    siren: str | None = None
    email: EmailStr | None = None
    telephone: str | None = None
    adresse: str | None = None
    code_postal: str | None = None
    ville: str | None = None

