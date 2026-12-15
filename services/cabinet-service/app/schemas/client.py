"""Pydantic schemas for Client."""

from __future__ import annotations

import uuid
from datetime import datetime

from app.models.client import StatutClient
from app.schemas.identifiants import ICE, IdentifiantFiscal
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ClientBase(BaseModel):
    cabinet_id: uuid.UUID
    comptable_affecte_id: uuid.UUID | None = None
    nom: str = Field(..., description="Raison sociale de l'entreprise cliente")
    ice: ICE = None
    identifiant_fiscal: IdentifiantFiscal = None
    registre_commerce: str | None = None
    forme_juridique: str | None = None
    email_contact: EmailStr
    telephone: str | None = None
    adresse: str | None = None
    code_postal: str | None = None
    ville: str | None = None


class ClientCreate(ClientBase):
    # Le cabinet est déduit du JWT : la valeur envoyée par le front est ignorée.
    cabinet_id: uuid.UUID | None = None
    # Identifiant du compte utilisateur CLIENT (renvoyé par POST /api/auth/invite).
    # Il devient l'identifiant du client, car l'app mobile utilise le `sub` du JWT
    # comme client_id (upload de factures, /api/clients/me).
    user_id: uuid.UUID | None = None


class ClientRead(ClientBase):
    id: uuid.UUID
    statut: StatutClient
    motif_suspension: str | None = None
    suspended_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ClientUpdate(BaseModel):
    nom: str | None = None
    comptable_affecte_id: uuid.UUID | None = None
    ice: ICE = None
    identifiant_fiscal: IdentifiantFiscal = None
    registre_commerce: str | None = None
    forme_juridique: str | None = None
    email_contact: EmailStr | None = None
    telephone: str | None = None
    adresse: str | None = None
    code_postal: str | None = None
    ville: str | None = None


class ClientStatusUpdate(BaseModel):
    statut: StatutClient
    motif: str | None = None

