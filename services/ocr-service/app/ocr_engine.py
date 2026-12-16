"""Moteur OCR : PaddleOCR (principal) avec repli sur Tesseract.

- PaddleOCR 3.x (API ``predict``) et 2.x (API ``ocr``) sont pris en charge.
- La confiance renvoyée est toujours mesurée par le moteur (moyenne des scores
  de reconnaissance), jamais une valeur fixe : une lecture pauvre doit se voir.
- Le texte est reconstitué ligne par ligne (tri par position), pour que
  l'extraction retrouve « Total TTC ....... 1 200,00 » sur une même ligne.
"""

from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np
from app.config import settings
from app.preprocessing import apply_adaptive_threshold
from shared.logging import get_logger

logger = get_logger(__name__)

# En dessous, la lecture PaddleOCR est jugée trop pauvre : on tente Tesseract en plus
MIN_USEFUL_CHARS = 40


def _quality(text: str, confidence: float) -> float:
    """Score de comparaison entre deux lectures : confiance pondérée par la quantité de texte."""
    useful = sum(ch.isalnum() for ch in text)
    return confidence * math.log1p(useful)


def _group_lines(items: list[tuple[float, float, float, str]]) -> str:
    """Regroupe des fragments (y_centre, x, hauteur, texte) en lignes lisibles."""
    if not items:
        return ""
    items = sorted(items, key=lambda it: (it[0], it[1]))
    lines: list[list[tuple[float, float, float, str]]] = []
    for item in items:
        if lines:
            last = lines[-1]
            ref_y = sum(i[0] for i in last) / len(last)
            ref_h = max(i[2] for i in last)
            if abs(item[0] - ref_y) <= max(ref_h * 0.5, 4):
                last.append(item)
                continue
        lines.append([item])
    return "\n".join("  ".join(t for _, _, _, t in sorted(line, key=lambda i: i[1])) for line in lines)


class OCREngine:
    def __init__(self) -> None:
        self.engine_type = "none"
        self._paddle: Any = None
        self._paddle_v3 = False
        self._easy: Any = None
        self._has_tesseract = False

        wanted = settings.OCR_ENGINE.lower()

        if wanted in ("auto", "paddle"):
            self._init_paddle()

        # EasyOCR : second moteur si PaddleOCR n'est pas installé (environnements de dev)
        if self._paddle is None and wanted in ("auto", "easyocr"):
            try:
                import easyocr

                self._easy = easyocr.Reader(["fr", "en"], gpu=settings.USE_GPU, verbose=False)
            except Exception:
                self._easy = None

        try:
            import pytesseract

            pytesseract.get_tesseract_version()
            self._has_tesseract = True
        except Exception:
            self._has_tesseract = False

        if self._paddle is not None:
            self.engine_type = "paddleocr"
        elif self._easy is not None:
            self.engine_type = "easyocr"
        elif self._has_tesseract:
            self.engine_type = "pytesseract"
        logger.info("ocr_engine_initialized", engine=self.engine_type, tesseract_fallback=self._has_tesseract)

    def _init_paddle(self) -> None:
        try:
            from paddleocr import PaddleOCR
        except ImportError:
            logger.info("paddleocr_not_installed")
            return
        try:
            try:
                # PaddleOCR 3.x : modèles légers, adaptés à un serveur sans carte graphique
                kwargs: dict[str, Any] = {
                    "use_doc_orientation_classify": False,
                    "use_doc_unwarping": False,
                    "use_textline_orientation": True,
                    "device": "gpu" if settings.USE_GPU else "cpu",
                    # Accélération oneDNN : désactivée par défaut, elle plante sur certaines
                    # versions de Paddle 3 (« ConvertPirAttribute2RuntimeAttribute not support »)
                    "enable_mkldnn": settings.OCR_ENABLE_MKLDNN,
                }
                # Modèles épinglés : dès qu'un nom est imposé, PaddleOCR ignore « lang ».
                # Mesuré sur une facture photo : détecteur mobile 3x plus rapide que le
                # choix par défaut, et il sépare mieux les colonnes quantité / montant.
                if settings.OCR_DET_MODEL:
                    kwargs["text_detection_model_name"] = settings.OCR_DET_MODEL
                if settings.OCR_REC_MODEL:
                    kwargs["text_recognition_model_name"] = settings.OCR_REC_MODEL
                if not (settings.OCR_DET_MODEL and settings.OCR_REC_MODEL):
                    kwargs["lang"] = settings.OCR_LANG
                self._paddle = PaddleOCR(**kwargs)
                self._paddle_v3 = hasattr(self._paddle, "predict")
            except TypeError:
                # PaddleOCR 2.x
                self._paddle = PaddleOCR(use_angle_cls=True, lang=settings.OCR_LANG, show_log=False)
                self._paddle_v3 = False
        except Exception as exc:  # modèles absents, mémoire insuffisante...
            logger.error("paddleocr_init_failed", error=f"{type(exc).__name__}: {exc}")
            self._paddle = None

    # ── PaddleOCR ─────────────────────────────────────
    def _run_paddle(self, image: np.ndarray) -> tuple[str, float]:
        bgr = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR) if image.ndim == 2 else image
        items: list[tuple[float, float, float, str]] = []
        scores: list[float] = []

        if self._paddle_v3:
            for res in self._paddle.predict(bgr) or []:
                data = res.json.get("res", res.json) if hasattr(res, "json") else res
                texts = data.get("rec_texts") or []
                rec_scores = data.get("rec_scores") or []
                polys = data.get("rec_polys") or data.get("dt_polys") or []
                for i, text in enumerate(texts):
                    if not str(text).strip():
                        continue
                    poly = np.asarray(polys[i]) if i < len(polys) else np.zeros((4, 2))
                    ys, xs = poly[:, 1], poly[:, 0]
                    items.append((float(ys.mean()), float(xs.min()), float(ys.max() - ys.min()), str(text)))
                    scores.append(float(rec_scores[i]) if i < len(rec_scores) else 0.0)
        else:
            result = self._paddle.ocr(bgr, cls=True)
            for line in (result[0] if result and result[0] else []):
                box, (text, score) = line[0], line[1]
                poly = np.asarray(box)
                ys, xs = poly[:, 1], poly[:, 0]
                items.append((float(ys.mean()), float(xs.min()), float(ys.max() - ys.min()), str(text)))
                scores.append(float(score))

        text = _group_lines(items)
        confidence = sum(scores) / len(scores) if scores else 0.0
        return text, round(confidence, 3)

    # ── EasyOCR ───────────────────────────────────────
    def _run_easyocr(self, image: np.ndarray) -> tuple[str, float]:
        items: list[tuple[float, float, float, str]] = []
        scores: list[float] = []
        for box, text, score in self._easy.readtext(image):
            if not str(text).strip():
                continue
            poly = np.asarray(box, dtype=float)
            ys, xs = poly[:, 1], poly[:, 0]
            items.append((float(ys.mean()), float(xs.min()), float(ys.max() - ys.min()), str(text)))
            scores.append(float(score))
        confidence = sum(scores) / len(scores) if scores else 0.0
        return _group_lines(items), round(confidence, 3)

    # ── Tesseract ─────────────────────────────────────
    def _run_tesseract(self, image: np.ndarray) -> tuple[str, float]:
        """Essaie l'image contrastée puis une variante binarisée, garde la meilleure lecture."""
        import pytesseract

        best = ("", 0.0)
        for variant in (image, apply_adaptive_threshold(image)):
            for psm in (4, 6):
                try:
                    data = pytesseract.image_to_data(
                        variant,
                        lang=settings.TESSERACT_LANG,
                        config=f"--oem 1 --psm {psm}",
                        output_type=pytesseract.Output.DICT,
                    )
                except Exception as exc:
                    logger.warning("tesseract_pass_failed", psm=psm, error=str(exc))
                    continue
                text, conf = self._tesseract_text(data)
                if _quality(text, conf) > _quality(*best):
                    best = (text, conf)
        return best

    @staticmethod
    def _tesseract_text(data: dict) -> tuple[str, float]:
        lines: dict[tuple[int, int, int], list[str]] = {}
        confs: list[float] = []
        for i, word in enumerate(data.get("text", [])):
            word = (word or "").strip()
            conf = float(data["conf"][i])
            if not word or conf < 0:
                continue
            key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
            lines.setdefault(key, []).append(word)
            confs.append(conf / 100.0)
        text = "\n".join(" ".join(words) for _, words in sorted(lines.items()))
        confidence = sum(confs) / len(confs) if confs else 0.0
        return text, round(confidence, 3)

    # ── Point d'entrée ────────────────────────────────
    def extract_text(self, preprocessed_image: np.ndarray) -> tuple[str, float]:
        """Renvoie (texte, confiance mesurée entre 0 et 1)."""
        best: tuple[str, float] = ("", 0.0)

        if self._paddle is not None:
            try:
                best = self._run_paddle(preprocessed_image)
            except Exception as exc:
                logger.error("paddleocr_failed", error=f"{type(exc).__name__}: {exc}")
        elif self._easy is not None:
            try:
                best = self._run_easyocr(preprocessed_image)
            except Exception as exc:
                logger.error("easyocr_failed", error=f"{type(exc).__name__}: {exc}")

        if self._has_tesseract and sum(c.isalnum() for c in best[0]) < MIN_USEFUL_CHARS:
            try:
                candidate = self._run_tesseract(preprocessed_image)
                if _quality(*candidate) > _quality(*best):
                    best = candidate
            except Exception as exc:
                logger.error("tesseract_failed", error=f"{type(exc).__name__}: {exc}")

        if not best[0]:
            # Aucun texte lu : pas de faux texte, la facture passera en saisie manuelle
            logger.error("ocr_no_text", engine=self.engine_type)
        return best[0].strip(), best[1]
