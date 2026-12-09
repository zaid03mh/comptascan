"""OCR Engine supporting PaddleOCR with EasyOCR and pytesseract fallback."""

from __future__ import annotations

import numpy as np
from app.config import settings
from shared.logging import get_logger

logger = get_logger(__name__)


class OCREngine:
    def __init__(self) -> None:
        self.engine_type = "fallback"
        self._paddle_ocr = None
        self._easy_ocr = None

        # 1. Try PaddleOCR
        try:
            from paddleocr import PaddleOCR
            self._paddle_ocr = PaddleOCR(use_angle_cls=True, lang=settings.OCR_LANG, show_log=False)
            self.engine_type = "paddleocr"
            logger.info("ocr_engine_initialized", engine="paddleocr")
            return
        except (ImportError, Exception):
            pass

        # 2. Try EasyOCR
        try:
            import easyocr
            self._easy_ocr = easyocr.Reader([settings.OCR_LANG, "en"], gpu=settings.USE_GPU)
            self.engine_type = "easyocr"
            logger.info("ocr_engine_initialized", engine="easyocr")
            return
        except (ImportError, Exception):
            pass

        # 3. Try pytesseract
        try:
            import pytesseract  # noqa: F401  (test de disponibilité)
            self.engine_type = "pytesseract"
            logger.info("ocr_engine_initialized", engine="pytesseract")
            return
        except (ImportError, Exception):
            pass

        logger.warning("ocr_engine_initialized", engine="none")

    def extract_text(self, preprocessed_image: np.ndarray) -> tuple[str, float]:
        """Extract text and confidence score from a preprocessed image array."""
        if self.engine_type == "paddleocr" and self._paddle_ocr:
            result = self._paddle_ocr.ocr(preprocessed_image, cls=True)
            lines = []
            scores = []
            if result and result[0]:
                for line in result[0]:
                    text = line[1][0]
                    score = float(line[1][1])
                    lines.append(text)
                    scores.append(score)
            raw_text = "\n".join(lines)
            avg_score = sum(scores) / len(scores) if scores else 0.0
            return raw_text, round(avg_score, 2)

        if self.engine_type == "easyocr" and self._easy_ocr:
            results = self._easy_ocr.readtext(preprocessed_image)
            lines = []
            scores = []
            for _bbox, text, score in results:
                lines.append(text)
                scores.append(float(score))
            raw_text = "\n".join(lines)
            avg_score = sum(scores) / len(scores) if scores else 0.0
            return raw_text, round(avg_score, 2)

        if self.engine_type == "pytesseract":
            import pytesseract  # noqa: F401  (test de disponibilité)
            try:
                raw_text = pytesseract.image_to_string(preprocessed_image, lang="fra")
                return raw_text.strip(), 0.85
            except Exception:
                pass

        # Aucun moteur OCR disponible : on ne fabrique pas de faux texte, la facture
        # passera en ECHEC_EXTRACTION et sera saisie à la main par le comptable.
        logger.error("ocr_no_engine_available", engine=self.engine_type)
        return "", 0.0

