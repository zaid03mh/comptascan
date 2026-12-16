"""Unit and integration tests for extraction-service."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
import pytest

from app.consumer import ExtractionConsumer
from app.llm_client import LLMExtractor
from app.schemas import ExtractedInvoiceData, ExtractedLineItem
from app.validators import (
    compute_confidence_score,
    validate_accounting_math,
    validate_and_enrich_extraction,
)
from shared.events import InvoiceOcrDone


def test_accounting_math_validation():
    # Exactly equal
    assert validate_accounting_math(40.42, 8.08, 48.50) is True

    # Within tolerance 0.05
    assert validate_accounting_math(100.00, 20.01, 120.00, tolerance=0.05) is True

    # Inconsistent math
    assert validate_accounting_math(50.00, 10.00, 75.00) is False

    # Missing fields
    assert validate_accounting_math(None, 10.00, 60.00) is False


def test_confidence_score_computation():
    data = ExtractedInvoiceData(
        fournisseur="TotalEnergies Marketing France",
        numero="FA-2026-9941",
        date_facture="2026-10-15",
        montant_ht=40.42,
        montant_tva=8.08,
        montant_ttc=48.50,
        is_valid_math=True,
        lignes=[
            ExtractedLineItem(
                description="Carburant",
                quantite=1.0,
                prix_unitaire_ht=40.42,
                taux_tva=20.0,
                montant_ttc=48.50,
            )
        ],
    )

    enriched = validate_and_enrich_extraction(data, ocr_confidence=0.95)
    assert enriched.is_valid_math is True
    assert enriched.confidence_score >= 0.80


@pytest.mark.asyncio
async def test_extractor_heuristic_from_raw_text():
    raw_ocr = (
        "TotalEnergies\n"
        "Carburant Excellium Diesel\n"
        "FACTURE N° FA-2026-9941\n"
        "Date: 15/10/2026\n"
        "TOTAL HT: 40.42 EUR\n"
        "TVA 20%: 8.08 EUR\n"
        "TOTAL TTC: 48.50 EUR\n"
    )

    extractor = LLMExtractor()
    extractor.provider, extractor.base_url = "ollama", "http://127.0.0.1:9"  # LLM injoignable : repli regex
    result = await extractor.extract_from_text(raw_ocr, ocr_confidence=0.90)

    assert result.fournisseur == "TotalEnergies"
    assert result.numero == "FA-2026-9941"
    assert result.date_facture == "2026-10-15"
    assert result.montant_ht == 40.42
    assert result.montant_tva == 8.08
    assert result.montant_ttc == 48.50
    assert result.is_valid_math is True
    # Le repli est tracé et jamais présenté comme fiable
    assert result.methode == "heuristique"
    assert result.confidence_score == 0.5


@pytest.mark.asyncio
async def test_extraction_consumer_process_message():
    raw_ocr = (
        "TotalEnergies Marketing\n"
        "FACTURE : FA-2026-001\n"
        "15/10/2026\n"
        "TOTAL HT : 100.00 EUR\n"
        "TVA 20% : 20.00 EUR\n"
        "TOTAL TTC : 120.00 EUR\n"
    )

    event = InvoiceOcrDone(
        invoice_id=uuid.uuid4(),
        cabinet_id=uuid.uuid4(),
        raw_text=raw_ocr,
        confidence=0.92,
        processed_at=datetime.now(timezone.utc),
    )

    consumer = ExtractionConsumer()
    consumer.extractor.provider = "ollama"
    consumer.extractor.base_url = "http://127.0.0.1:9"  # LLM injoignable : repli regex
    extracted_event = await consumer.process_message(event)

    assert extracted_event.invoice_id == event.invoice_id
    assert extracted_event.cabinet_id == event.cabinet_id
    assert extracted_event.fournisseur == "TotalEnergies Marketing"
    assert extracted_event.numero == "FA-2026-001"
    assert extracted_event.montant_ttc == 120.00
    assert extracted_event.methode == "heuristique"
    assert extracted_event.confidence_score == 0.5
    # Le texte OCR et sa confiance suivent jusqu'à invoice-service (affichés à la validation)
    assert extracted_event.raw_text == raw_ocr
    assert extracted_event.ocr_confidence == 0.92


@pytest.mark.asyncio
async def test_local_mode_never_calls_the_network(monkeypatch):
    import httpx

    def interdit(**kwargs):
        raise AssertionError("aucun appel réseau attendu en mode local")

    monkeypatch.setattr(httpx, "AsyncClient", interdit)
    extractor = LLMExtractor()
    extractor.provider = "local"
    result = await extractor.extract_from_text(
        "Marjane Holding\nFACTURE N° F-12\nTOTAL TTC : 120,00 MAD\n", ocr_confidence=0.9
    )
    assert result.methode == "heuristique"
    assert result.montant_ttc == 120.0


@pytest.mark.asyncio
async def test_deepseek_call_uses_json_mode_and_bearer(monkeypatch):
    import json as _json

    import httpx

    captured: dict = {}
    llm_answer = {
        "fournisseur": "Maroc Telecom", "numero": "F-77", "date_facture": "2026-11-02",
        "montant_ht": 100.0, "montant_tva": 20.0, "montant_ttc": 120.0, "devise": "MAD",
        "lignes": [],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers["authorization"]
        captured["body"] = _json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": _json.dumps(llm_answer)}}]})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw)
    )

    extractor = LLMExtractor()
    extractor.provider, extractor.api_key = "deepseek", "sk-test"
    extractor.base_url, extractor.model = "https://api.deepseek.com", "deepseek-flash"
    result = await extractor.extract_from_text("Maroc Telecom ...", ocr_confidence=0.9)

    assert captured["url"] == "https://api.deepseek.com/chat/completions"
    assert captured["auth"] == "Bearer sk-test"
    assert captured["body"]["model"] == "deepseek-flash"
    assert captured["body"]["response_format"] == {"type": "json_object"}
    assert result.methode == "llm"
    assert result.fournisseur == "Maroc Telecom"
    assert result.is_valid_math is True


@pytest.mark.asyncio
async def test_deepseek_without_key_falls_back_to_heuristic():
    extractor = LLMExtractor()
    extractor.provider, extractor.api_key = "deepseek", None
    result = await extractor.extract_from_text("Fournisseur X\nTOTAL TTC: 12.00\n", ocr_confidence=0.9)
    assert result.methode == "heuristique"


def test_moroccan_context_currency_vat_and_amounts():
    from app.llm_client import _parse_amount
    from app.schemas import ExtractedInvoiceData, ExtractedLineItem
    from app.validators import validate_and_enrich_extraction

    assert _parse_amount("1 234,50") == 1234.5
    assert _parse_amount("1.234,50") == 1234.5
    assert _parse_amount("399.00") == 399.0

    ok = validate_and_enrich_extraction(ExtractedInvoiceData(
        fournisseur="Maroc Telecom", numero="F1", date_facture="2026-12-01",
        montant_ht=100.0, montant_tva=14.0, montant_ttc=114.0, devise="Dhs",
        lignes=[ExtractedLineItem(description="x", prix_unitaire_ht=100.0, taux_tva=14.0, montant_ttc=114.0)],
    ))
    assert ok.devise == "MAD" and ok.taux_tva_conformes

    # 5,5 % est un taux français : signalé et pénalisé
    fr = validate_and_enrich_extraction(ExtractedInvoiceData(
        fournisseur="Maroc Telecom", numero="F1", date_facture="2026-12-01",
        montant_ht=100.0, montant_tva=5.5, montant_ttc=105.5, devise=None,
        lignes=[ExtractedLineItem(description="x", prix_unitaire_ht=100.0, taux_tva=5.5, montant_ttc=105.5)],
    ))
    assert fr.devise == "MAD" and not fr.taux_tva_conformes
    assert fr.confidence_score < ok.confidence_score
