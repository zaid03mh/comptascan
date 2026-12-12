"""Contrôle des pièces téléversées : taille maximale et type réel du fichier (signature binaire)."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import HTTPException, UploadFile, status

_CHUNK = 1024 * 1024


@dataclass(frozen=True)
class FileKind:
    mime_type: str
    extension: str


# Seuls les formats que l'OCR (OpenCV) sait décoder sont acceptés
_SIGNATURES: tuple[tuple[bytes, FileKind], ...] = (
    (b"\xff\xd8\xff", FileKind("image/jpeg", ".jpg")),
    (b"\x89PNG\r\n\x1a\n", FileKind("image/png", ".png")),
)


def detect_kind(content: bytes) -> FileKind | None:
    for magic, kind in _SIGNATURES:
        if content.startswith(magic):
            return kind
    # WebP : "RIFF" + taille sur 4 octets + "WEBP"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return FileKind("image/webp", ".webp")
    return None


async def read_validated_upload(file: UploadFile, max_bytes: int) -> tuple[bytes, FileKind]:
    """Lit le fichier par morceaux sans dépasser ``max_bytes``, puis vérifie son type réel.

    Le ``Content-Type`` et l'extension envoyés par le client ne sont pas pris en compte :
    seul le contenu fait foi.
    """
    buffer = bytearray()
    while chunk := await file.read(_CHUNK):
        buffer.extend(chunk)
        if len(buffer) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"Fichier trop volumineux (maximum {max_bytes // (1024 * 1024)} Mo)",
            )

    if not buffer:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Le fichier est vide")

    content = bytes(buffer)
    kind = detect_kind(content)
    if kind is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Format non pris en charge : envoyez une photo JPEG, PNG ou WebP",
        )
    return content, kind
