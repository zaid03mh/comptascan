"""Score de risque d'une facture d'achat (0 à 100) pour trier la file de validation.

Le score estime la probabilité qu'une pièce soit fausse, mal lue ou fiscalement
problématique, pour que le comptable vérifie d'abord les plus risquées. Il combine :

- des contrôles sur la pièce elle-même (lecture, cohérence HT + TVA = TTC, taux de TVA
  marocain, dates, paiement en espèces) ;
- l'historique du client : fournisseur nouveau, montant inhabituel pour ce
  fournisseur, part des pièces de ce fournisseur déjà rejetées.

Chaque point ajouté est expliqué par un motif lisible, affiché au comptable.
Les seuils sont volontairement simples et ajustables ici.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from datetime import date

from app.models.extraction import Extraction
from app.models.facture import Facture, StatutFacture
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

# Taux de TVA en vigueur au Maroc (avec une tolérance d'arrondi)
TAUX_TVA_MAROC = (0.0, 7.0, 10.0, 14.0, 20.0)
TOLERANCE_TAUX = 0.6  # points de pourcentage
# Au-delà, un paiement en espèces rend la TVA en principe non déductible (à confirmer par le comptable)
SEUIL_ESPECES_MAD = 5000.0
SEUIL_MONTANT_ELEVE_MAD = 50000.0

NIVEAU_ELEVE = 60
NIVEAU_MOYEN = 30


@dataclass
class Historique:
    """Ce que l'on sait des pièces passées du même client chez le même fournisseur."""

    montants: list[float] = field(default_factory=list)
    decidees: int = 0
    rejetees: int = 0


@dataclass
class Evaluation:
    score: int
    motifs: list[str]

    @property
    def niveau(self) -> str:
        return niveau(self.score)


def niveau(score: int | None) -> str:
    if score is None:
        return "INCONNU"
    if score >= NIVEAU_ELEVE:
        return "ELEVE"
    if score >= NIVEAU_MOYEN:
        return "MOYEN"
    return "FAIBLE"


def _fmt(montant: float) -> str:
    return f"{montant:,.2f}".replace(",", " ").replace(".", ",")


def evaluer(
    facture: Facture,
    historique: Historique,
    confiance: float | None = None,
    methode: str | None = None,
    aujourd_hui: date | None = None,
) -> Evaluation:
    """Calcul pur (sans base de données) : facile à tester et à expliquer."""
    aujourd_hui = aujourd_hui or date.today()
    points: list[tuple[int, str]] = []

    # 1. Qualité de la lecture automatique
    if confiance is not None:
        if confiance < 0.5:
            points.append((25, f"Lecture automatique peu fiable (confiance {confiance:.0%})"))
        elif confiance < 0.75:
            points.append((10, f"Lecture automatique moyenne (confiance {confiance:.0%})"))
    if methode == "heuristique":
        points.append((10, "Extraction de secours (modèle d'IA indisponible)"))

    # 2. Champs indispensables manquants
    manquants = [
        nom
        for nom, valeur in (
            ("fournisseur", facture.fournisseur),
            ("numéro", facture.numero_facture),
            ("date", facture.date_facture),
            ("montant TTC", facture.montant_ttc),
        )
        if not valeur
    ]
    if manquants:
        points.append((min(8 * len(manquants), 24), "Champs manquants : " + ", ".join(manquants)))

    # 3. Doublon probable
    if facture.doublon_de:
        points.append((35, "Doublon probable d'une autre pièce (même fournisseur et même numéro)"))

    # 4. Cohérence des montants
    ht, tva, ttc = facture.montant_ht, facture.montant_tva, facture.montant_ttc
    if ht is not None and tva is not None and ttc is not None:
        ecart = abs((ht + tva) - ttc)
        if ecart > max(1.0, 0.01 * abs(ttc)):
            points.append((25, f"HT + TVA ≠ TTC (écart de {_fmt(ecart)})"))
        if ht > 0 and tva >= 0:
            taux = tva / ht * 100
            if all(abs(taux - t) > TOLERANCE_TAUX for t in TAUX_TVA_MAROC):
                points.append((10, f"Taux de TVA inhabituel ({taux:.1f} %), hors 0/7/10/14/20 %"))
    if ttc is not None and ttc <= 0:
        points.append((15, "Montant TTC nul ou négatif"))

    # 5. Dates
    if facture.date_facture:
        if facture.date_facture > aujourd_hui:
            points.append((15, "Date de facture dans le futur"))
        elif (aujourd_hui - facture.date_facture).days > 365:
            points.append((10, "Facture de plus d'un an"))
    if facture.date_echeance and facture.date_facture and facture.date_echeance < facture.date_facture:
        points.append((10, "Échéance antérieure à la date de facture"))

    # 6. Fiscalité marocaine : paiement en espèces
    mode = (facture.mode_paiement or "").lower()
    if ttc is not None and ttc >= SEUIL_ESPECES_MAD and ("esp" in mode or "cash" in mode):
        points.append((15, f"Paiement en espèces ≥ {_fmt(SEUIL_ESPECES_MAD)} MAD : TVA peut-être non déductible"))

    if ttc is not None and ttc >= SEUIL_MONTANT_ELEVE_MAD:
        points.append((10, f"Montant élevé ({_fmt(ttc)} {facture.devise})"))

    # 7. Historique du client chez ce fournisseur
    if facture.fournisseur:
        if not historique.montants and historique.decidees == 0:
            points.append((5, "Premier achat chez ce fournisseur"))
        if ttc is not None and len(historique.montants) >= 3:
            mediane = statistics.median(historique.montants)
            if mediane > 0 and ttc > 3 * mediane:
                points.append((15, f"Montant inhabituel : plus de 3 fois le montant habituel ({_fmt(mediane)})"))
        if historique.decidees >= 2 and historique.rejetees:
            taux_rejet = historique.rejetees / historique.decidees
            points.append(
                (round(20 * taux_rejet), f"{historique.rejetees} pièce(s) de ce fournisseur déjà rejetée(s)")
            )

    points = [(p, m) for p, m in points if p > 0]
    points.sort(key=lambda pm: pm[0], reverse=True)
    score = min(100, sum(p for p, _ in points))
    return Evaluation(score=score, motifs=[m for _, m in points])


async def charger_historique(session: AsyncSession, facture: Facture) -> Historique:
    """Pièces passées du même client chez le même fournisseur (hors pièce évaluée)."""
    if not facture.fournisseur:
        return Historique()
    meme_fournisseur = (
        Facture.cabinet_id == facture.cabinet_id,
        Facture.client_id == facture.client_id,
        Facture.id != facture.id,
        func.lower(func.trim(Facture.fournisseur)) == facture.fournisseur.strip().lower(),
    )
    montants = (
        await session.execute(
            select(Facture.montant_ttc).where(
                *meme_fournisseur,
                Facture.statut == StatutFacture.VALIDEE,
                Facture.montant_ttc.is_not(None),
            )
        )
    ).scalars().all()
    compte = dict(
        (
            await session.execute(
                select(Facture.statut, func.count(Facture.id))
                .where(*meme_fournisseur, Facture.statut.in_((StatutFacture.VALIDEE, StatutFacture.REJETEE)))
                .group_by(Facture.statut)
            )
        ).all()
    )
    validees = compte.get(StatutFacture.VALIDEE, 0)
    rejetees = compte.get(StatutFacture.REJETEE, 0)
    return Historique(montants=[float(m) for m in montants], decidees=validees + rejetees, rejetees=rejetees)


async def evaluer_et_enregistrer(
    session: AsyncSession,
    facture: Facture,
    confiance: float | None = None,
    methode: str | None = None,
) -> Evaluation:
    """Évalue la facture et range le résultat sur la ligne (sans valider la transaction)."""
    if confiance is None:
        derniere = (
            await session.execute(
                select(Extraction.confidence_score, Extraction.donnees_extraites)
                .where(Extraction.facture_id == facture.id)
                .order_by(Extraction.created_at.desc())
                .limit(1)
            )
        ).first()
        if derniere is not None:
            confiance = derniere[0]
            methode = methode or (derniere[1] or {}).get("methode")
    evaluation = evaluer(facture, await charger_historique(session, facture), confiance, methode)
    facture.risque_score = evaluation.score
    facture.risque_motifs = evaluation.motifs
    return evaluation
