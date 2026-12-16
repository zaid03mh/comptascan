"""Pydantic event schemas and RabbitMQ queue / routing-key constants."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from typing import Optional

from pydantic import BaseModel, Field

# ── Queue / routing-key constants ──────────────────

QUEUE_INVOICE_UPLOADED = "invoice.uploaded"
QUEUE_INVOICE_OCR_DONE = "invoice.ocr_done"
QUEUE_INVOICE_EXTRACTED = "invoice.extracted"
QUEUE_CLIENT_SUSPENDED = "client.suspended"
QUEUE_CLIENT_STATUS_CHANGED = "client.status_changed"
QUEUE_INVOICE_FAILED = "invoice.failed"
QUEUE_CLIENT_ASSIGNED = "client.assigned"

# Messages qu'aucun service n'a pu traiter : conservés ici pour analyse / rejeu
DEAD_LETTER_QUEUE = "comptascan.dead-letters"

EXCHANGE_NAME = "comptascan.events"

ALL_QUEUES = [
    QUEUE_INVOICE_UPLOADED,
    QUEUE_INVOICE_OCR_DONE,
    QUEUE_INVOICE_EXTRACTED,
    QUEUE_CLIENT_SUSPENDED,
    QUEUE_CLIENT_STATUS_CHANGED,
    QUEUE_INVOICE_FAILED,
    QUEUE_CLIENT_ASSIGNED,
]


# ── Event schemas ──────────────────────────────────


class InvoiceUploaded(BaseModel):
    """Emitted when a client uploads a new invoice image."""

    event: str = Field(default=QUEUE_INVOICE_UPLOADED, frozen=True)
    invoice_id: UUID
    cabinet_id: UUID
    client_id: UUID
    storage_path: str  # MinIO object key
    uploaded_at: datetime


class InvoiceOcrDone(BaseModel):
    """Emitted when the OCR service has finished processing an image."""

    event: str = Field(default=QUEUE_INVOICE_OCR_DONE, frozen=True)
    invoice_id: UUID
    cabinet_id: UUID
    raw_text: str
    confidence: float
    processed_at: datetime


class InvoiceExtracted(BaseModel):
    """Emitted when structured data has been extracted from the OCR text."""

    event: str = Field(default=QUEUE_INVOICE_EXTRACTED, frozen=True)
    invoice_id: UUID
    cabinet_id: UUID
    fournisseur: str | None = None
    numero: str | None = None
    date_facture: datetime | None = None
    montant_ht: float | None = None
    montant_tva: float | None = None
    montant_ttc: float | None = None
    devise: str = "EUR"
    lignes: list[dict] = Field(default_factory=list)
    confidence_score: float = 0.0
    # "llm" (Ollama) ou "heuristique" (repli regex quand le LLM ne répond pas)
    methode: str = "llm"
    # Texte lu par l'OCR et sa confiance : affichés au comptable lors de la validation
    raw_text: str = ""
    ocr_confidence: float | None = None
    extracted_at: datetime


class InvoiceFailed(BaseModel):
    """Emitted when a stage of the pipeline (ocr, extraction) cannot process an invoice.

    Consumed by invoice-service, which moves the invoice to ECHEC_EXTRACTION so the
    comptable sees it and can retry or enter it manually.
    """

    event: str = Field(default=QUEUE_INVOICE_FAILED, frozen=True)
    invoice_id: UUID
    cabinet_id: UUID
    stage: str  # "ocr" | "extraction"
    reason: str
    failed_at: datetime


class ClientAssigned(BaseModel):
    """Emitted by cabinet-service when a client's assigned comptable changes.

    ``comptable_user_id`` is the comptable's user account id (the ``sub`` of their JWT),
    or None when the client is no longer assigned (visible to every comptable of the cabinet).
    """

    event: str = Field(default=QUEUE_CLIENT_ASSIGNED, frozen=True)
    client_id: UUID
    cabinet_id: UUID
    comptable_user_id: Optional[UUID] = None
    assigned_at: datetime


class ClientSuspended(BaseModel):
    """Emitted when a client's access is suspended by the comptable."""

    event: str = Field(default=QUEUE_CLIENT_SUSPENDED, frozen=True)
    client_id: UUID
    cabinet_id: UUID
    reason: str | None = None
    suspended_at: datetime


class ClientStatusChanged(BaseModel):
    """Emitted on every change of a client's access status (ACTIF, SUSPENDU, REVOQUE).

    Consumed by auth-service (blocks login / refresh and revokes sessions) and by
    invoice-service (refuses uploads from a client whose access is not ACTIF).
    """

    event: str = Field(default=QUEUE_CLIENT_STATUS_CHANGED, frozen=True)
    client_id: UUID
    cabinet_id: UUID
    statut: str
    reason: str | None = None
    changed_at: datetime
