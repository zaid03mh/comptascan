"""Score de risque : contrôles de la pièce, historique du fournisseur, tri de la file."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.events.consumers import handle_invoice_extracted
from app.models.facture import Facture, StatutFacture
from app.services.risk import Historique, evaluer, niveau
from shared.events import InvoiceExtracted

AUJOURD_HUI = date(2026, 12, 16)


def _facture(**champs) -> Facture:
    base = dict(
        id=uuid.uuid4(),
        cabinet_id=uuid.uuid4(),
        client_id=uuid.uuid4(),
        statut=StatutFacture.A_VALIDER,
        storage_path="x/y.jpg",
        filename="y.jpg",
        fournisseur="Marjane",
        numero_facture="F-1",
        date_facture=date(2026, 12, 1),
        montant_ht=1000.0,
        montant_tva=200.0,
        montant_ttc=1200.0,
        devise="MAD",
    )
    base.update(champs)
    return Facture(**base)


def _historique_habituel() -> Historique:
    return Historique(montants=[1100.0, 1250.0, 1180.0], decidees=3, rejetees=0)


def test_facture_propre_et_habituelle_est_a_faible_risque():
    ev = evaluer(_facture(), _historique_habituel(), confiance=0.95, aujourd_hui=AUJOURD_HUI)
    assert ev.score == 0
    assert ev.motifs == []
    assert ev.niveau == "FAIBLE"


def test_incoherence_des_montants_et_taux_de_tva_inconnu():
    ev = evaluer(
        _facture(montant_ht=1000.0, montant_tva=130.0, montant_ttc=1500.0),
        _historique_habituel(),
        confiance=0.95,
        aujourd_hui=AUJOURD_HUI,
    )
    assert any("HT + TVA ≠ TTC" in m for m in ev.motifs)
    assert any("Taux de TVA inhabituel" in m for m in ev.motifs)
    assert ev.score >= 35


@pytest.mark.parametrize("taux", [0, 7, 10, 14, 20])
def test_taux_de_tva_marocains_acceptes(taux):
    ht = 1000.0
    ev = evaluer(
        _facture(montant_ht=ht, montant_tva=ht * taux / 100, montant_ttc=ht * (1 + taux / 100)),
        _historique_habituel(),
        confiance=0.95,
        aujourd_hui=AUJOURD_HUI,
    )
    assert not any("Taux de TVA" in m for m in ev.motifs)


def test_doublon_lecture_faible_et_champs_manquants_donnent_un_risque_eleve():
    ev = evaluer(
        _facture(doublon_de=uuid.uuid4(), numero_facture=None, date_facture=None),
        _historique_habituel(),
        confiance=0.3,
        aujourd_hui=AUJOURD_HUI,
    )
    assert ev.niveau == "ELEVE"
    # Le motif le plus lourd vient en premier
    assert ev.motifs[0].startswith("Doublon probable")
    assert any("numéro" in m and "date" in m for m in ev.motifs)


def test_montant_inhabituel_et_fournisseur_souvent_rejete():
    historique = Historique(montants=[1000.0, 1100.0, 900.0], decidees=4, rejetees=2)
    ev = evaluer(
        _facture(montant_ht=5000.0, montant_tva=1000.0, montant_ttc=6000.0),
        historique,
        confiance=0.95,
        aujourd_hui=AUJOURD_HUI,
    )
    assert any("Montant inhabituel" in m for m in ev.motifs)
    assert any("déjà rejetée" in m for m in ev.motifs)


def test_paiement_especes_au_dessus_du_seuil():
    ev = evaluer(
        _facture(montant_ht=5000.0, montant_tva=1000.0, montant_ttc=6000.0, mode_paiement="Espèces"),
        _historique_habituel(),
        confiance=0.95,
        aujourd_hui=AUJOURD_HUI,
    )
    assert any("espèces" in m for m in ev.motifs)


def test_dates_suspectes_et_nouveau_fournisseur():
    ev = evaluer(
        _facture(date_facture=date(2027, 3, 1)), Historique(), confiance=0.95, aujourd_hui=AUJOURD_HUI
    )
    assert any("futur" in m for m in ev.motifs)
    assert any("Premier achat" in m for m in ev.motifs)


def test_niveaux():
    assert niveau(None) == "INCONNU"
    assert niveau(10) == "FAIBLE"
    assert niveau(30) == "MOYEN"
    assert niveau(60) == "ELEVE"


@pytest.mark.asyncio
async def test_extraction_calcule_le_risque_et_la_liste_se_trie_par_risque(
    client: AsyncClient,
    db_session: AsyncSession,
    cabinet_id: uuid.UUID,
    client_user_id: uuid.UUID,
    comptable_auth_headers: dict[str, str],
):
    propre = Facture(
        cabinet_id=cabinet_id, client_id=client_user_id, statut=StatutFacture.RECUE,
        storage_path="a.jpg", filename="a.jpg",
    )
    douteuse = Facture(
        cabinet_id=cabinet_id, client_id=client_user_id, statut=StatutFacture.RECUE,
        storage_path="b.jpg", filename="b.jpg",
    )
    db_session.add_all([propre, douteuse])
    await db_session.commit()

    maintenant = datetime.now(timezone.utc)
    await handle_invoice_extracted(
        InvoiceExtracted(
            invoice_id=propre.id, cabinet_id=cabinet_id, fournisseur="Marjane", numero="F-10",
            date_facture=maintenant, montant_ht=100.0, montant_tva=20.0, montant_ttc=120.0,
            devise="MAD", confidence_score=0.95, raw_text="MARJANE\nTotal TTC 120,00",
            ocr_confidence=0.93, extracted_at=maintenant,
        ),
        session=db_session,
    )
    await handle_invoice_extracted(
        InvoiceExtracted(
            invoice_id=douteuse.id, cabinet_id=cabinet_id, fournisseur="Inconnu SARL",
            montant_ht=100.0, montant_tva=5.0, montant_ttc=300.0, devise="MAD",
            confidence_score=0.2, methode="heuristique", extracted_at=maintenant,
        ),
        session=db_session,
    )

    resp = await client.get("/api/factures?tri=risque", headers=comptable_auth_headers)
    assert resp.status_code == 200
    items = resp.json()
    assert [i["id"] for i in items] == [str(douteuse.id), str(propre.id)]
    assert items[0]["risque_niveau"] == "ELEVE"
    assert items[0]["risque_motifs"]
    assert items[1]["risque_score"] < items[0]["risque_score"]

    # Le texte lu par l'OCR est conservé pour la validation
    detail = (await client.get(f"/api/factures/{propre.id}", headers=comptable_auth_headers)).json()
    assert detail["extractions"][0]["raw_text"].startswith("MARJANE")

    # Valeur de tri inconnue refusée
    assert (await client.get("/api/factures?tri=hasard", headers=comptable_auth_headers)).status_code == 422


@pytest.mark.asyncio
async def test_correction_recalcule_le_risque(
    client: AsyncClient,
    db_session: AsyncSession,
    cabinet_id: uuid.UUID,
    client_user_id: uuid.UUID,
    comptable_auth_headers: dict[str, str],
):
    facture = Facture(
        cabinet_id=cabinet_id, client_id=client_user_id, statut=StatutFacture.A_VALIDER,
        storage_path="c.jpg", filename="c.jpg", fournisseur="Lydec", numero_facture="L-1",
        date_facture=date.today(), montant_ht=100.0, montant_tva=20.0, montant_ttc=999.0,
    )
    db_session.add(facture)
    await db_session.commit()

    resp = await client.put(
        f"/api/factures/{facture.id}", headers=comptable_auth_headers, json={"montant_ttc": 120.0}
    )
    assert resp.status_code == 200
    assert not any("HT + TVA" in m for m in resp.json()["risque_motifs"])
