"""Accounting validators: HT + TVA = TTC consistency and confidence score calculation."""

from __future__ import annotations

from app.schemas import ExtractedInvoiceData


# Taux de TVA en vigueur au Maroc (Code général des impôts) : normal, réduits, exonéré
TAUX_TVA_MAROC = (20.0, 14.0, 10.0, 7.0, 0.0)

# Écritures courantes du dirham sur les tickets et factures
_ALIAS_DEVISE = {"DH": "MAD", "DHS": "MAD", "DIRHAM": "MAD", "DIRHAMS": "MAD", "MAD": "MAD"}


def normalize_devise(devise: str | None) -> str:
    """Code ISO de la devise ; le dirham (DH, Dhs…) devient MAD, MAD par défaut."""
    if not devise or not devise.strip():
        return "MAD"
    code = devise.strip().upper().rstrip(".")
    return _ALIAS_DEVISE.get(code, code[:10])


def taux_tva_conformes(data: ExtractedInvoiceData) -> bool:
    """Chaque taux de TVA lu sur les lignes est-il un taux marocain légal ?"""
    return all(
        any(abs(ligne.taux_tva - taux) < 0.05 for taux in TAUX_TVA_MAROC) for ligne in data.lignes
    )


def validate_accounting_math(
    montant_ht: float | None,
    montant_tva: float | None,
    montant_ttc: float | None,
    tolerance: float = 0.05,
) -> bool:
    """Vérifie si Montant HT + Montant TVA = Montant TTC avec une tolérance pour les arrondis."""
    if montant_ht is None or montant_tva is None or montant_ttc is None:
        return False

    calculated_ttc = round(montant_ht + montant_tva, 2)
    diff = abs(calculated_ttc - round(montant_ttc, 2))
    return diff <= tolerance


def compute_confidence_score(
    data: ExtractedInvoiceData,
    ocr_confidence: float = 0.85,
) -> float:
    """Calcule le score de confiance global de l'extraction."""
    score = 0.0

    # 1. Présence du fournisseur
    if data.fournisseur and len(data.fournisseur.strip()) > 2:
        score += 0.20

    # 2. Présence du numéro de facture
    if data.numero and len(data.numero.strip()) > 1:
        score += 0.15

    # 3. Présence de la date
    if data.date_facture:
        score += 0.15

    # 4. Cohérence comptable HT + TVA = TTC
    if data.is_valid_math:
        score += 0.30
    elif data.montant_ttc is not None and data.montant_ttc > 0:
        score += 0.15

    # 5. Présence de lignes de détail
    if data.lignes and len(data.lignes) > 0:
        score += 0.10

    # Un taux de TVA hors barème marocain signale une lecture probablement erronée
    if not data.taux_tva_conformes:
        score -= 0.10

    # 6. Pondération par la qualité de l'OCR amont
    ocr_factor = max(0.5, min(1.0, ocr_confidence))
    final_score = round(score * ocr_factor, 2)

    return min(1.0, max(0.0, final_score))


def validate_and_enrich_extraction(
    data: ExtractedInvoiceData,
    ocr_confidence: float = 0.85,
) -> ExtractedInvoiceData:
    """Valide les calculs arithmétiques et enrichit l'objet avec le score de confiance final."""
    # Auto-complétion si 2 valeurs sur 3 sont fournies
    if data.montant_ht is not None and data.montant_ttc is not None and data.montant_tva is None:
        data.montant_tva = round(data.montant_ttc - data.montant_ht, 2)
    elif data.montant_ttc is not None and data.montant_tva is not None and data.montant_ht is None:
        data.montant_ht = round(data.montant_ttc - data.montant_tva, 2)

    data.devise = normalize_devise(data.devise)
    data.taux_tva_conformes = taux_tva_conformes(data)

    data.is_valid_math = validate_accounting_math(
        montant_ht=data.montant_ht,
        montant_tva=data.montant_tva,
        montant_ttc=data.montant_ttc,
    )

    data.confidence_score = compute_confidence_score(
        data=data,
        ocr_confidence=ocr_confidence,
    )

    return data

