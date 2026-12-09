"""Unit and integration tests for ocr-service."""

from __future__ import annotations

import io
import uuid
from datetime import datetime, timezone
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pytest

from app.consumer import OcrConsumer
from app.ocr_engine import OCREngine
from app.preprocessing import (
    apply_adaptive_threshold,
    bytes_to_cv2,
    deskew,
    preprocess_image,
    to_grayscale,
)
from shared.events import InvoiceUploaded


def create_synthetic_invoice_image() -> bytes:
    """Generate a clean synthetic invoice ticket image in memory."""
    img = Image.new("RGB", (600, 400), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    text = (
        "TotalEnergies Marketing France\n"
        "FACTURE N: FA-2026-9941\n"
        "Date: 15/10/2026\n"
        "Carburant Excellium: 40.42 EUR HT\n"
        "TVA 20%: 8.08 EUR\n"
        "Total TTC: 48.50 EUR\n"
        "Paiement: Carte Bancaire"
    )
    draw.text((20, 20), text, fill=(0, 0, 0))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_preprocessing_opencv_pipeline():
    image_bytes = create_synthetic_invoice_image()

    # Step 1: decode
    cv_img = bytes_to_cv2(image_bytes)
    assert cv_img is not None
    assert cv_img.shape[0] == 400
    assert cv_img.shape[1] == 600

    # Step 2: grayscale
    gray = to_grayscale(cv_img)
    assert len(gray.shape) == 2

    # Step 3: deskew
    straight = deskew(gray)
    assert straight.shape == gray.shape

    # Step 4: adaptive threshold
    thresh = apply_adaptive_threshold(straight)
    assert thresh.shape == gray.shape

    # Full pipeline helper
    clean = preprocess_image(image_bytes)
    assert clean.shape == gray.shape


def test_ocr_engine_extraction():
    image_bytes = create_synthetic_invoice_image()
    clean = preprocess_image(image_bytes)

    engine = OCREngine()
    raw_text, confidence = engine.extract_text(clean)

    assert isinstance(raw_text, str)
    assert len(raw_text) > 0
    assert 0.0 <= confidence <= 1.0


@pytest.mark.asyncio
async def test_ocr_consumer_process_message(monkeypatch, tmp_path):
    image_bytes = create_synthetic_invoice_image()
    storage_path = "cabinet_1/client_1/2026/11/test_inv.png"

    # Save to local test path
    local_file = tmp_path / storage_path
    local_file.parent.mkdir(parents=True, exist_ok=True)
    local_file.write_bytes(image_bytes)

    consumer = OcrConsumer()
    consumer.storage._storage.local_path = tmp_path

    event = InvoiceUploaded(
        invoice_id=uuid.uuid4(),
        cabinet_id=uuid.uuid4(),
        client_id=uuid.uuid4(),
        storage_path=storage_path,
        uploaded_at=datetime.now(timezone.utc),
    )

    result = await consumer.process_message(event)

    assert result.invoice_id == event.invoice_id
    assert result.cabinet_id == event.cabinet_id
    assert len(result.raw_text) > 0
    assert result.confidence >= 0.0

