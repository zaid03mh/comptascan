"""Banc d'essai de la lecture des factures : OCR (PaddleOCR/Tesseract) + extraction.

Mesure, sur un jeu de factures dont on connaît la bonne réponse, la part de pièces
où le fournisseur, la date et le montant TTC sont correctement extraits. À relancer
après chaque changement de moteur, de prétraitement ou de modèle.

Jeu d'essai (ne pas commiter de vraies factures : tools/bench/ est ignoré par git) :
    tools/bench/factures/
        f01.jpg, f02.jpg, ...
        attendu.csv      séparateur « ; », en-tête obligatoire :
                         fichier;fournisseur;date;montant_ttc
                         f01.jpg;Marjane;2026-11-02;120.00

Utilisation (dépendances d'ocr-service et d'extraction-service installées) :
    python tools/bench_extraction.py tools/bench/factures
    python tools/bench_extraction.py tools/bench/factures --provider local   # sans envoi externe
    python tools/bench_extraction.py tools/bench/factures --seuil-ttc 0.9    # échoue sous 90 %
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import difflib
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]


def _importer_depuis(dossier: Path) -> None:
    """Les deux services ont un paquet « app » : on les charge l'un après l'autre."""
    for nom in [m for m in sys.modules if m == "app" or m.startswith("app.")]:
        del sys.modules[nom]
    sys.path.insert(0, str(dossier))


def _norm(texte: str | None) -> str:
    texte = unicodedata.normalize("NFKD", texte or "").encode("ascii", "ignore").decode()
    texte = re.sub(r"\b(sa|sarl|sas|ste|societe|ltd)\b", " ", texte.lower())
    return re.sub(r"[^a-z0-9]+", " ", texte).strip()


def fournisseur_ok(attendu: str, obtenu: str | None) -> bool:
    a, o = _norm(attendu), _norm(obtenu)
    if not a or not o:
        return False
    return a in o or o in a or difflib.SequenceMatcher(None, a, o).ratio() >= 0.8


def montant_ok(attendu: str, obtenu: float | None) -> bool:
    try:
        return obtenu is not None and abs(float(attendu) - float(obtenu)) <= 0.01
    except ValueError:
        return False


def date_ok(attendu: str, obtenu: str | None) -> bool:
    return bool(attendu) and bool(obtenu) and str(obtenu)[:10] == attendu


def lire_attendus(dossier: Path) -> list[dict]:
    with open(dossier / "attendu.csv", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def ocr_du_jeu(dossier: Path, lignes: list[dict], ocr_dir: Path) -> dict[str, tuple[str, float, float]]:
    _importer_depuis(ocr_dir)
    from app.ocr_engine import OCREngine
    from app.preprocessing import preprocess_image

    moteur = OCREngine()
    print(f"Moteur OCR : {moteur.engine_type}")
    resultats = {}
    for ligne in lignes:
        debut = time.perf_counter()
        image = preprocess_image((dossier / ligne["fichier"]).read_bytes())
        texte, confiance = moteur.extract_text(image)
        resultats[ligne["fichier"]] = (texte, confiance, time.perf_counter() - debut)
    return resultats


async def extraction_du_jeu(textes: dict, extraction_dir: Path, provider: str | None) -> dict:
    _importer_depuis(extraction_dir)
    from app.llm_client import LLMExtractor

    extracteur = LLMExtractor()
    if provider:
        extracteur.provider = provider
    print(f"Extraction : {extracteur.provider}")
    sorties = {}
    for fichier, (texte, confiance, _) in textes.items():
        sorties[fichier] = await extracteur.extract_from_text(texte, ocr_confidence=confiance)
    return sorties


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dossier", type=Path)
    parser.add_argument("--ocr-dir", type=Path, default=RACINE / "services" / "ocr-service")
    parser.add_argument("--extraction-dir", type=Path, default=RACINE / "services" / "extraction-service")
    parser.add_argument("--provider", choices=["deepseek", "ollama", "local"], help="Remplace LLM_PROVIDER")
    parser.add_argument("--seuil-ttc", type=float, default=0.0, help="Code retour 1 si le taux TTC est inférieur")
    args = parser.parse_args()

    sys.path.insert(0, str(RACINE / "services" / "shared"))
    lignes = lire_attendus(args.dossier)
    if not lignes:
        print("attendu.csv est vide.")
        return 2

    textes = ocr_du_jeu(args.dossier, lignes, args.ocr_dir)
    extraits = asyncio.run(extraction_du_jeu(textes, args.extraction_dir, args.provider))

    details, scores = [], {"fournisseur": 0, "date": 0, "montant_ttc": 0}
    marque = {True: "oui", False: "NON"}
    print(f"\n{'Fichier':<22} {'Fourn.':^7} {'Date':^6} {'TTC':^5} {'Car.':>6} {'OCR':>5} {'Durée':>6}")
    for ligne in lignes:
        fichier = ligne["fichier"]
        texte, conf_ocr, duree = textes[fichier]
        ex = extraits[fichier]
        ok = {
            "fournisseur": fournisseur_ok(ligne["fournisseur"], ex.fournisseur),
            "date": date_ok(ligne["date"], ex.date_facture),
            "montant_ttc": montant_ok(ligne["montant_ttc"], ex.montant_ttc),
        }
        for champ, valeur in ok.items():
            scores[champ] += valeur
        print(
            f"{fichier:<22} {marque[ok['fournisseur']]:^7} {marque[ok['date']]:^6} {marque[ok['montant_ttc']]:^5} "
            f"{len(texte):>6} {conf_ocr:>5.2f} {duree:>5.1f}s"
        )
        details.append({
            "fichier": fichier, "ok": ok, "chars_ocr": len(texte), "confiance_ocr": conf_ocr,
            "duree_ocr_s": round(duree, 2), "attendu": ligne,
            "obtenu": {"fournisseur": ex.fournisseur, "date": ex.date_facture, "montant_ttc": ex.montant_ttc},
            "methode": ex.methode, "confiance_extraction": ex.confidence_score,
        })

    n = len(lignes)
    taux = {champ: round(v / n, 3) for champ, v in scores.items()}
    print(f"\nSur {n} facture(s) : fournisseur {taux['fournisseur']:.0%}, date {taux['date']:.0%}, "
          f"TTC {taux['montant_ttc']:.0%}  (objectif : TTC ≥ 90 %, fournisseur ≥ 80 %)")
    (args.dossier / "resultats.json").write_text(
        json.dumps({"taux": taux, "details": details}, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    return 1 if taux["montant_ttc"] < args.seuil_ttc else 0


if __name__ == "__main__":
    raise SystemExit(main())
