"""Lecture des images de factures depuis MinIO (S3) ou le disque local selon STORAGE_BACKEND."""

from __future__ import annotations

from pathlib import Path

from app.config import settings
from shared.logging import get_logger
from shared.storage import ObjectStorage

logger = get_logger(__name__)


class StorageReader:
    def __init__(self) -> None:
        self._storage = ObjectStorage(
            backend=settings.STORAGE_BACKEND,
            local_path=settings.LOCAL_STORAGE_PATH,
            endpoint=settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            bucket=settings.MINIO_BUCKET,
            secure=settings.MINIO_SECURE,
        )

    async def get_image_bytes(self, storage_path: str) -> bytes:
        """Récupère les octets de l'image stockée sous la clé ``storage_path``."""
        data = await self._storage.get(storage_path)
        if data:
            return data

        # Développement local hors Docker : stockage par défaut de invoice-service dans le monorepo
        if settings.STORAGE_BACKEND.lower() == "local":
            repo_storage = (
                Path(__file__).resolve().parents[3]
                / "services" / "invoice-service" / "storage" / "factures" / storage_path
            )
            if repo_storage.is_file():
                return repo_storage.read_bytes()

        raise FileNotFoundError(f"Image introuvable : {storage_path}")
