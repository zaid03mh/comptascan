"""Prétraitement des photos de factures avant l'OCR (OpenCV).

Les pièces arrivent surtout en photo de téléphone, pas en scan : on corrige
l'orientation EXIF, on ramène l'image à une taille utile (~2000 px), on renforce
le contraste localement et on redresse le texte. On ne binarise PAS ici : un
seuillage agressif détruit le texte d'une photo ; seul le moteur Tesseract en
essaie une variante binarisée (voir ocr_engine.py).
"""

from __future__ import annotations

import io

import cv2
import numpy as np
from PIL import Image, ImageOps

# Côté le plus long visé : assez de pixels par caractère, sans exploser le temps d'OCR
TARGET_LONG_SIDE = 2000
MIN_LONG_SIDE = 1200
MAX_DESKEW_ANGLE = 15.0


def bytes_to_cv2(image_bytes: bytes) -> np.ndarray:
    """Décode l'image en tableau BGR, en appliquant l'orientation EXIF du téléphone."""
    try:
        with Image.open(io.BytesIO(image_bytes)) as pil:
            pil = ImageOps.exif_transpose(pil).convert("RGB")
            return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
    except Exception:
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("Impossible de décoder les octets de l'image")
        return image


def to_grayscale(image: np.ndarray) -> np.ndarray:
    """Convertit en niveaux de gris."""
    if len(image.shape) == 2:
        return image
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def resize_for_ocr(image: np.ndarray) -> np.ndarray:
    """Ramène le côté le plus long autour de 2000 px (réduit les photos 12 Mpx, agrandit les petites)."""
    h, w = image.shape[:2]
    long_side = max(h, w)
    if long_side > TARGET_LONG_SIDE * 1.2:
        scale = TARGET_LONG_SIDE / long_side
        return cv2.resize(image, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
    if long_side < MIN_LONG_SIDE:
        scale = MIN_LONG_SIDE / long_side
        return cv2.resize(image, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_CUBIC)
    return image


def enhance_contrast(gray: np.ndarray) -> np.ndarray:
    """Contraste local (CLAHE) : compense l'éclairage inégal d'une photo."""
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gray)


def deskew(image: np.ndarray) -> np.ndarray:
    """Redresse un texte légèrement penché (±15°), mesuré sur les seuls pixels d'encre."""
    gray = to_grayscale(image)
    # Pixels de texte : sombres sur fond clair (Otsu inversé)
    _, ink = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    coords = np.column_stack(np.where(ink > 0))
    if len(coords) < 50:
        return image

    angle = cv2.minAreaRect(coords.astype(np.float32))[-1]
    # OpenCV renvoie un angle dans [0, 90[ ou ]-90, 0] selon la version : on ramène à ±45°
    if angle > 45:
        angle -= 90
    elif angle < -45:
        angle += 90

    if abs(angle) <= 0.5 or abs(angle) > MAX_DESKEW_ANGLE:
        return image

    (h, w) = image.shape[:2]
    m = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
    return cv2.warpAffine(image, m, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def apply_adaptive_threshold(gray: np.ndarray) -> np.ndarray:
    """Binarisation adaptative douce (variante essayée par Tesseract seulement)."""
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    return cv2.adaptiveThreshold(
        blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 15
    )


def preprocess_image(image_bytes: bytes) -> np.ndarray:
    """Décodage (EXIF) -> taille utile -> gris -> contraste -> redressement."""
    img = bytes_to_cv2(image_bytes)
    img = resize_for_ocr(img)
    gray = enhance_contrast(to_grayscale(img))
    return deskew(gray)
