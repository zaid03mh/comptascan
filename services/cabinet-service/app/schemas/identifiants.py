"""Validation des identifiants d'entreprise marocains."""

from __future__ import annotations

from typing import Annotated

from pydantic import AfterValidator


def _ice(value: str | None) -> str | None:
    """ICE : Identifiant Commun de l'Entreprise, 15 chiffres (espaces tolérés à la saisie)."""
    if value is None:
        return None
    digits = value.replace(" ", "")
    if not digits:
        return None
    if not (digits.isdigit() and len(digits) == 15):
        raise ValueError("L'ICE doit comporter exactement 15 chiffres")
    return digits


def _identifiant_fiscal(value: str | None) -> str | None:
    """IF : identifiant fiscal attribué par la DGI (chiffres, 7 à 10 en pratique)."""
    if value is None:
        return None
    digits = value.replace(" ", "")
    if not digits:
        return None
    if not (digits.isdigit() and 6 <= len(digits) <= 15):
        raise ValueError("L'identifiant fiscal (IF) doit être composé de 6 à 15 chiffres")
    return digits


ICE = Annotated[str | None, AfterValidator(_ice)]
IdentifiantFiscal = Annotated[str | None, AfterValidator(_identifiant_fiscal)]
