"""LLM client for invoice extraction via Ollama with heuristic fallback."""

from __future__ import annotations

import json
import re

import httpx
from app.config import settings
from app.prompts import SYSTEM_PROMPT, build_user_prompt
from app.schemas import ExtractedInvoiceData, ExtractedLineItem
from app.validators import validate_and_enrich_extraction
from shared.logging import get_logger

logger = get_logger(__name__)

# Une extraction par regex n'est jamais présentée comme fiable
HEURISTIC_MAX_CONFIDENCE = 0.5


def _parse_amount(raw: str) -> float:
    """« 1 234,50 » / « 1.234,50 » / « 1234.50 » → 1234.5 (séparateur décimal = dernier . ou ,)."""
    cleaned = raw.replace("\u00a0", "").replace(" ", "")
    decimal_sep = max(cleaned.rfind(","), cleaned.rfind("."))
    integer = cleaned[:decimal_sep].replace(",", "").replace(".", "")
    return float(f"{integer}.{cleaned[decimal_sep + 1:]}")


class LLMExtractor:
    def __init__(self) -> None:
        self.provider = settings.LLM_PROVIDER.lower()
        if self.provider == "deepseek":
            self.base_url = settings.DEEPSEEK_BASE_URL.rstrip("/")
            self.model = settings.DEEPSEEK_MODEL
            self.api_key = settings.DEEPSEEK_API_KEY
        else:
            self.base_url = settings.OLLAMA_BASE_URL.rstrip("/")
            self.model = settings.OLLAMA_MODEL
            self.api_key = None

    async def extract_from_text(
        self,
        raw_text: str,
        ocr_confidence: float = 0.85,
    ) -> ExtractedInvoiceData:
        """Appelle le LLM configuré pour extraire les données, ou utilise le parseur de repli.

        ``LLM_PROVIDER=local`` : mode « sans envoi externe », aucune donnée ne quitte le
        serveur ; seul le parseur local est utilisé (moins précis, signalé au comptable).
        """
        if self.provider == "local":
            logger.info("extraction_local_only")
            return self._local_extraction(raw_text, ocr_confidence)
        try:
            if self.provider == "deepseek":
                extracted = await self._call_deepseek(raw_text)
            else:
                extracted = await self._call_ollama(raw_text)
            logger.info("llm_extraction_success", provider=self.provider, model=self.model)
            return validate_and_enrich_extraction(extracted, ocr_confidence)
        except Exception as exc:
            # Niveau error : sans LLM, la qualité d'extraction chute nettement
            logger.error(
                "llm_unavailable_using_heuristic_fallback",
                provider=self.provider,
                error=str(exc),
                base_url=self.base_url,
            )
            return self._local_extraction(raw_text, ocr_confidence)

    def _local_extraction(self, raw_text: str, ocr_confidence: float) -> ExtractedInvoiceData:
        extracted = self._heuristic_fallback(raw_text)
        enriched = validate_and_enrich_extraction(extracted, ocr_confidence)
        # Le repli reste visible pour le comptable : méthode tracée et confiance plafonnée
        enriched.methode = "heuristique"
        enriched.confidence_score = min(enriched.confidence_score, HEURISTIC_MAX_CONFIDENCE)
        return enriched

    async def _call_deepseek(self, raw_text: str) -> ExtractedInvoiceData:
        """API DeepSeek (format OpenAI) en mode JSON."""
        if not self.api_key:
            raise RuntimeError("DEEPSEEK_API_KEY absente")
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(raw_text)},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.1,
            "stream": False,
        }
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = await client.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"] or "{}"
            return ExtractedInvoiceData.model_validate(json.loads(content))

    async def _call_ollama(self, raw_text: str) -> ExtractedInvoiceData:
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "format": "json",
            "stream": False,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(raw_text)},
            ],
            "options": {"temperature": 0.1},
        }

        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            content = data.get("message", {}).get("content", "{}")
            parsed_json = json.loads(content)
            return ExtractedInvoiceData.model_validate(parsed_json)

    def _heuristic_fallback(self, text: str) -> ExtractedInvoiceData:
        """Parseur heuristique regex robuste de repli lorsque le serveur Ollama est inaccessible."""
        lines = [line.strip() for line in text.split("\n") if line.strip()]

        fournisseur = lines[0] if lines else "Fournisseur Inconnu"
        numero = None
        date_facture = None
        montant_ht = None
        montant_tva = None
        montant_ttc = None

        # Regex pour numéro de facture
        num_match = re.search(r"(?:FACTURE\s*(?:N[°oO]|NUM[EÉ]RO)?|FAC|INV|N[°oO])\s*[:#\-]?\s*([A-Za-z0-9][A-Za-z0-9\-_/]+)", text, re.I)
        if num_match:
            numero = num_match.group(1).strip()

        # Regex pour date (JJ/MM/AAAA ou AAAA-MM-JJ)
        date_match = re.search(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", text)
        if date_match:
            d, m, y = date_match.groups()
            date_facture = f"{y}-{m.zfill(2)}-{d.zfill(2)}"
        else:
            iso_match = re.search(r"(\d{4})-(\d{2})-(\d{2})", text)
            if iso_match:
                date_facture = iso_match.group(0)

        # Regex pour montants
        # Montants marocains : « 1 234,50 », « 1.234,50 » ou « 1234.50 »
        amount = r"(\d{1,3}(?:[ .\u00a0]\d{3})*[.,]\d{2}|\d+[.,]\d{2})"
        ttc_match = re.search(r"(?:TOTAL\s*TTC|TTC|TOTAL\s*[ÀA]\s*PAYER|NET\s*[ÀA]\s*PAYER)\s*[:=]?\s*" + amount, text, re.I)
        if ttc_match:
            montant_ttc = _parse_amount(ttc_match.group(1))

        ht_match = re.search(r"(?:TOTAL\s*HT|HT|SOUS-TOTAL)\s*[:=]?\s*" + amount, text, re.I)
        if ht_match:
            montant_ht = _parse_amount(ht_match.group(1))

        tva_match = re.search(r"(?:TVA|MONTANT\s*TVA)\s*(?:\d+(?:[.,]\d+)?\s*%)?\s*[:=]?\s*" + amount, text, re.I)
        if tva_match:
            montant_tva = _parse_amount(tva_match.group(1))

        # Reconstitution mathématique si nécessaire
        if montant_ttc and montant_ht and not montant_tva:
            montant_tva = round(montant_ttc - montant_ht, 2)
        elif montant_ttc and not montant_ht:
            montant_ht = round(montant_ttc / 1.20, 2)
            montant_tva = round(montant_ttc - montant_ht, 2)

        lignes = []
        if montant_ht and montant_ttc:
            lignes.append(
                ExtractedLineItem(
                    description=lines[1] if len(lines) > 1 else "Prestation / Marchandise",
                    quantite=1.0,
                    prix_unitaire_ht=montant_ht,
                    taux_tva=20.0,
                    montant_ttc=montant_ttc,
                )
            )

        return ExtractedInvoiceData(
            fournisseur=fournisseur,
            numero=numero,
            date_facture=date_facture,
            montant_ht=montant_ht,
            montant_tva=montant_tva,
            montant_ttc=montant_ttc,
            devise="MAD",
            lignes=lignes,
        )
