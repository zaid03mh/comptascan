"""Pydantic schemas for Cabinet."""

from __future__ import annotations

import uuid
from datetime import datetime

from app.schemas.identifiants import ICE, IdentifiantFiscal
from pydantic import BaseModel, ConfigDict, EmailStr


class CabinetBase(BaseModel):
    nom: str
    ice: ICE = None
    identifiant_fiscal: IdentifiantFiscal = None
    registre_commerce: str | None = None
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
    ice: ICE = None
    identifiant_fiscal: IdentifiantFiscal = None
    registre_commerce: str | None = None
    email: EmailStr | None = None
    telephone: str | None = None
    adresse: str | None = None
    code_postal: str | None = None
    ville: str | None = None

