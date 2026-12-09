"""Accounting validators: HT + TVA = TTC consistency and confidence score calculation."""

from __future__ import annotations

from app.schemas import ExtractedInvoiceData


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

