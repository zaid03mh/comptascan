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
    # Une petite image est agrandie (côté long ≥ 1200 px) en gardant ses proportions
    assert len(clean.shape) == 2
    assert max(clean.shape) == 1200
    assert clean.shape[1] / clean.shape[0] == pytest.approx(600 / 400, rel=0.01)


def test_large_photo_is_downscaled_and_exif_rotation_applied():
    from app.preprocessing import resize_for_ocr

    photo = np.full((4000, 3000, 3), 255, dtype=np.uint8)  # photo de téléphone 12 Mpx
    assert max(resize_for_ocr(photo).shape[:2]) == 2000

    # Une photo prise en portrait est stockée couchée avec une étiquette EXIF d'orientation
    img = Image.new("RGB", (300, 200), "white")
    exif = img.getexif()
    exif[0x0112] = 6  # rotation de 90° à appliquer
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif)
    assert bytes_to_cv2(buf.getvalue()).shape[:2] == (300, 200)


def test_ocr_confidence_is_measured_not_hardcoded():
    """La confiance vient du moteur : sans moteur, ni texte ni confiance inventés."""
    engine = OCREngine()
    engine._paddle = engine._easy = None
    engine._has_tesseract = False
    assert engine.extract_text(np.full((100, 100), 255, dtype=np.uint8)) == ("", 0.0)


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



@pytest.mark.asyncio
async def test_ocr_failure_is_reported_not_swallowed(monkeypatch):
    """Une erreur d'OCR publie invoice.failed et conserve le message en dead-letter."""
    import uuid
    from datetime import datetime, timezone

    import app.consumer as consumer_module
    from shared.events import QUEUE_INVOICE_FAILED, InvoiceUploaded

    published, parked = [], []

    async def fake_publish(connection, routing_key, event):
        published.append((routing_key, event))

    async def fake_park(connection, origin_queue, body, error):
        parked.append((origin_queue, error))

    monkeypatch.setattr(consumer_module, "_HAS_AIO_PIKA", True)
    monkeypatch.setattr(consumer_module, "publish_event", fake_publish, raising=False)
    monkeypatch.setattr(consumer_module, "park_dead_letter", fake_park, raising=False)

    consumer = consumer_module.OcrConsumer()

    async def boom(*args, **kwargs):
        raise ValueError("image illisible")

    monkeypatch.setattr(consumer, "process_message", boom)
    event = InvoiceUploaded(
        invoice_id=uuid.uuid4(), cabinet_id=uuid.uuid4(), client_id=uuid.uuid4(),
        storage_path="a/b.jpg", uploaded_at=datetime.now(timezone.utc),
    )
    await consumer.handle_raw(event.model_dump_json().encode(), connection=object())

    assert published[0][0] == QUEUE_INVOICE_FAILED
    assert published[0][1].stage == "ocr"
    assert "image illisible" in published[0][1].reason
    assert parked and parked[0][0] == "ocr-service.invoice.uploaded"

    # Un message illisible est conservé, sans fausse alerte sur une facture
    published.clear()
    await consumer.handle_raw(b"pas du json", connection=object())
    assert published == [] and len(parked) == 2
