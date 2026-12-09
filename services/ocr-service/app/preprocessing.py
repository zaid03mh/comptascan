"""Image preprocessing with OpenCV (grayscale, deskew, adaptive thresholding)."""

from __future__ import annotations

import cv2
import numpy as np


def bytes_to_cv2(image_bytes: bytes) -> np.ndarray:
    """Convert raw image bytes to an OpenCV BGR numpy array."""
    nparr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Impossible de décoder les octets de l'image")
    return image


def to_grayscale(image: np.ndarray) -> np.ndarray:
    """Convert image to grayscale."""
    if len(image.shape) == 2:
        return image
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def deskew(image: np.ndarray) -> np.ndarray:
    """Detect text orientation angle and deskew image."""
    gray = to_grayscale(image)
    coords = np.column_stack(np.where(gray < 255))
    if len(coords) < 10:
        return image

    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    elif angle > 45:
        angle = 90 - angle

    # N'appliquer la rotation que si l'angle est significatif (> 0.5 degré)
    if abs(angle) > 0.5:
        (h, w) = image.shape[:2]
        center = (w // 2, h // 2)
        m = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(
            image,
            m,
            (w, h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE,
        )
        return rotated
    return image


def apply_adaptive_threshold(gray: np.ndarray) -> np.ndarray:
    """Apply Gaussian blur and Otsu / adaptive thresholding."""
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    thresh = cv2.adaptiveThreshold(
        blurred,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        11,
        2,
    )
    return thresh


def preprocess_image(image_bytes: bytes) -> np.ndarray:
    """Full preprocessing pipeline for OCR: decode -> grayscale -> deskew -> threshold."""
    img = bytes_to_cv2(image_bytes)
    gray = to_grayscale(img)
    straight = deskew(gray)
    clean = apply_adaptive_threshold(straight)
    return clean

