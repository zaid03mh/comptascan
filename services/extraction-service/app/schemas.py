"""Pydantic schemas for LLM invoice extraction output."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class ExtractedLineItem(BaseModel):
    description: str = Field(..., description="Désignation de l'article ou de la prestation")
    quantite: float = Field(default=1.0, description="Quantité")
    prix_unitaire_ht: float = Field(..., description="Prix unitaire hors taxes")
    taux_tva: float = Field(default=20.0, description="Taux de TVA en pourcentage (ex: 20.0)")
    montant_ttc: float = Field(..., description="Montant total TTC pour cette ligne")


class ExtractedInvoiceData(BaseModel):
    fournisseur: Optional[str] = Field(None, description="Nom ou raison sociale du fournisseur")
    numero: Optional[str] = Field(None, description="Numéro de facture ou référence ticket")
    date_facture: Optional[str] = Field(None, description="Date au format YYYY-MM-DD")
    montant_ht: Optional[float] = Field(None, description="Montant total Hors Taxes")
    montant_tva: Optional[float] = Field(None, description="Montant total de la TVA")
    montant_ttc: Optional[float] = Field(None, description="Montant total TTC à payer")
    devise: str = Field(default="EUR", description="Devise (ex: EUR, USD, CHF)")
    lignes: List[ExtractedLineItem] = Field(default_factory=list, description="Détail des lignes de facture")
    confidence_score: float = Field(default=0.0, description="Score de confiance global (0.0 à 1.0)")
    is_valid_math: bool = Field(default=False, description="Vrai si HT + TVA = TTC à 0.05 EUR près")
    methode: str = Field(default="llm", description="'llm' (Ollama) ou 'heuristique' (repli regex)")

