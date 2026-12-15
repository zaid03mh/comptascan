"""Export service for accounting entries (CSV, JSON, FEC)."""

from __future__ import annotations

import csv
import io
import json
from typing import Sequence

from app.models.facture import Facture, StatutFacture


_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _safe_cell(value: str | None) -> str:
    """Neutralise l'injection de formules dans Excel / LibreOffice.

    Le fournisseur ou le numéro viennent de l'OCR d'une photo envoyée par le client :
    un texte comme ``=HYPERLINK(...)`` serait sinon exécuté à l'ouverture de l'export.
    """
    if not value:
        return ""
    return f"'{value}" if value.startswith(_FORMULA_PREFIXES) else value


# ── Journal des achats (Plan Comptable Général Marocain) ──────────────
# Comptes par défaut ; le compte de charge dépend de la catégorie saisie par le comptable.
COMPTE_FOURNISSEURS = "4411"  # Fournisseurs
COMPTE_TVA_RECUPERABLE = "34552"  # État - TVA récupérable sur charges
COMPTE_CHARGE_DEFAUT = "6125"  # Achats non stockés de matières et fournitures
COMPTES_CHARGE = {
    "marchandise": "6111",  # Achats de marchandises
    "location": "6131",  # Locations et charges locatives
    "loyer": "6131",
    "transport": "6142",  # Transports
    "deplacement": "6143",  # Déplacements, missions et réceptions
    "restaurant": "6143",
    "reception": "6143",
    "telecom": "6145",  # Frais postaux et de télécommunications
    "telephone": "6145",
    "internet": "6145",
}


def _sans_accents(text: str) -> str:
    import unicodedata

    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def compte_de_charge(categorie: str | None) -> str:
    if not categorie:
        return COMPTE_CHARGE_DEFAUT
    cle = _sans_accents(categorie).lower()
    for mot, compte in COMPTES_CHARGE.items():
        if mot in cle:
            return compte
    return COMPTE_CHARGE_DEFAUT


def _montant(value: float | None) -> str:
    return f"{(value or 0.0):.2f}".replace(".", ",")


class ExportService:
    @staticmethod
    def export_csv(factures: Sequence[Facture]) -> str:
        output = io.StringIO()
        writer = csv.writer(output, delimiter=";")
        writer.writerow([
            "ID",
            "Client ID",
            "Statut",
            "Fournisseur",
            "Numéro Facture",
            "Date Facture",
            "Date Échéance",
            "Montant HT",
            "Montant TVA",
            "Montant TTC",
            "Devise",
            "Catégorie",
        ])

        for f in factures:
            writer.writerow([
                str(f.id),
                str(f.client_id),
                f.statut,
                _safe_cell(f.fournisseur),
                _safe_cell(f.numero_facture),
                f.date_facture.isoformat() if f.date_facture else "",
                f.date_echeance.isoformat() if f.date_echeance else "",
                f.montant_ht or 0.0,
                f.montant_tva or 0.0,
                f.montant_ttc or 0.0,
                _safe_cell(f.devise),
                _safe_cell(f.categorie),
            ])

        return output.getvalue()

    @staticmethod
    def export_json(factures: Sequence[Facture]) -> str:
        data = [
            {
                "id": str(f.id),
                "client_id": str(f.client_id),
                "statut": f.statut,
                "fournisseur": f.fournisseur,
                "numero_facture": f.numero_facture,
                "date_facture": f.date_facture.isoformat() if f.date_facture else None,
                "montant_ht": f.montant_ht,
                "montant_tva": f.montant_tva,
                "montant_ttc": f.montant_ttc,
                "devise": f.devise,
                "categorie": f.categorie,
            }
            for f in factures
        ]
        return json.dumps(data, indent=2, ensure_ascii=False)

    @staticmethod
    def export_journal_achats(factures: Sequence[Facture]) -> str:
        """Écritures du journal des achats (PCGNM), importables dans un logiciel comptable.

        Une facture validée = 3 lignes équilibrées : charge HT et TVA récupérable au débit,
        fournisseur TTC au crédit. Les factures non validées ne sont pas exportées.
        """
        output = io.StringIO()
        writer = csv.writer(output, delimiter=";")
        writer.writerow(["Journal", "Date", "N° pièce", "Compte", "Libellé", "Débit", "Crédit", "Devise"])

        for f in factures:
            if f.statut != StatutFacture.VALIDEE or not f.montant_ttc:
                continue
            ht = f.montant_ht if f.montant_ht is not None else f.montant_ttc - (f.montant_tva or 0.0)
            tva = round(f.montant_ttc - ht, 2)
            date = f.date_facture.strftime("%d/%m/%Y") if f.date_facture else ""
            piece = _safe_cell(f.numero_facture or str(f.id)[:8])
            libelle = _safe_cell(f"{f.fournisseur or 'Fournisseur'} {f.numero_facture or ''}".strip())
            devise = _safe_cell(f.devise)

            writer.writerow(["ACH", date, piece, compte_de_charge(f.categorie), libelle, _montant(ht), "", devise])
            if tva:
                writer.writerow(["ACH", date, piece, COMPTE_TVA_RECUPERABLE, libelle, _montant(tva), "", devise])
            writer.writerow(["ACH", date, piece, COMPTE_FOURNISSEURS, libelle, "", _montant(f.montant_ttc), devise])

        return output.getvalue()
