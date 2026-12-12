"""Export service for accounting entries (CSV, JSON, FEC)."""

from __future__ import annotations

import csv
import io
import json
from typing import Sequence

from app.models.facture import Facture


_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _safe_cell(value: str | None) -> str:
    """Neutralise l'injection de formules dans Excel / LibreOffice.

    Le fournisseur ou le numéro viennent de l'OCR d'une photo envoyée par le client :
    un texte comme ``=HYPERLINK(...)`` serait sinon exécuté à l'ouverture de l'export.
    """
    if not value:
        return ""
    return f"'{value}" if value.startswith(_FORMULA_PREFIXES) else value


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

