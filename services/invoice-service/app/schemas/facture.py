"""Pydantic schemas for Facture."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import List, Optional

from app.models.facture import StatutFacture
from app.schemas.extraction import ExtractionRead
from app.services.risk import niveau
from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator


class _AvecRisque(BaseModel):
    """Score de risque (0-100), ses motifs et le niveau qui en découle."""

    risque_score: Optional[int] = None
    risque_motifs: List[str] = Field(default_factory=list)

    @field_validator("risque_motifs", mode="before")
    @classmethod
    def _motifs_vides(cls, value):
        return value or []

    @computed_field
    @property
    def risque_niveau(self) -> str:
        """FAIBLE, MOYEN, ELEVE ou INCONNU (pas encore évaluée)."""
        return niveau(self.risque_score)


class LigneFactureSchema(BaseModel):
    id: Optional[uuid.UUID] = None
    description: str
    quantite: float = 1.0
    prix_unitaire_ht: float
    taux_tva: float = 20.0
    montant_ttc: float

    model_config = ConfigDict(from_attributes=True)


class FactureUploadResponse(BaseModel):
    id: uuid.UUID
    cabinet_id: uuid.UUID
    client_id: uuid.UUID
    statut: StatutFacture
    storage_path: str
    filename: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FactureListItem(_AvecRisque):
    id: uuid.UUID
    cabinet_id: uuid.UUID
    client_id: uuid.UUID
    statut: StatutFacture
    filename: str
    fournisseur: Optional[str] = None
    numero_facture: Optional[str] = None
    date_facture: Optional[date] = None
    montant_ttc: Optional[float] = None
    devise: str = "MAD"
    categorie: Optional[str] = None
    doublon_de: Optional[uuid.UUID] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FactureRead(_AvecRisque):
    id: uuid.UUID
    cabinet_id: uuid.UUID
    client_id: uuid.UUID
    statut: StatutFacture
    storage_path: str
    filename: str
    mime_type: str
    image_url: Optional[str] = None  # URL signée MinIO temporaire

    fournisseur: Optional[str] = None
    numero_facture: Optional[str] = None
    date_facture: Optional[date] = None
    date_echeance: Optional[date] = None
    montant_ht: Optional[float] = None
    montant_tva: Optional[float] = None
    montant_ttc: Optional[float] = None
    devise: str = "MAD"
    categorie: Optional[str] = None
    mode_paiement: Optional[str] = None

    validee_par: Optional[uuid.UUID] = None
    validee_le: Optional[datetime] = None
    motif_rejet: Optional[str] = None
    motif_echec: Optional[str] = None
    doublon_de: Optional[uuid.UUID] = None

    created_at: datetime
    updated_at: datetime

    lignes: List[LigneFactureSchema] = Field(default_factory=list)
    extractions: List[ExtractionRead] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class FactureCorrectionRequest(BaseModel):
    fournisseur: Optional[str] = None
    numero_facture: Optional[str] = None
    date_facture: Optional[date] = None
    date_echeance: Optional[date] = None
    montant_ht: Optional[float] = None
    montant_tva: Optional[float] = None
    montant_ttc: Optional[float] = None
    devise: Optional[str] = "MAD"
    categorie: Optional[str] = None
    mode_paiement: Optional[str] = None
    lignes: Optional[List[LigneFactureSchema]] = None


class FactureValidationRequest(BaseModel):
    action: str = Field(..., description="'VALIDER' ou 'REJETER'")
    motif_rejet: Optional[str] = None

