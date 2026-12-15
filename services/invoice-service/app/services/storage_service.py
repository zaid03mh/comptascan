"""Stockage des justificatifs : MinIO (S3) ou disque local selon STORAGE_BACKEND."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.core.config import settings
from shared.logging import get_logger
from shared.storage import ObjectStorage

logger = get_logger(__name__)


class StorageService:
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

    def build_object_key(
        self,
        cabinet_id: uuid.UUID,
        client_id: uuid.UUID,
        facture_id: uuid.UUID,
        extension: str = ".jpg",
    ) -> str:
        """Construit le chemin conforme : cabinet_id/client_id/AAAA/MM/facture_id.ext

        L'extension vient du type réellement détecté, jamais du nom envoyé par le client.
        """
        now = datetime.now(timezone.utc)
        return f"{cabinet_id}/{client_id}/{now.strftime('%Y')}/{now.strftime('%m')}/{facture_id}{extension}"

    async def upload_file(
        self,
        storage_path: str,
        content: bytes,
        mime_type: str = "image/jpeg",
    ) -> str:
        try:
            await self._storage.put(storage_path, content, mime_type)
            return storage_path
        except Exception as exc:
            logger.error("storage_upload_failed", storage_path=storage_path, error=str(exc))
            raise

    async def get_presigned_url(self, facture_id: uuid.UUID) -> str:
        """URL de téléchargement authentifiée (Bearer requis) de l'image d'une facture."""
        return f"/api/factures/{facture_id}/raw"

    async def get_file_content(self, storage_path: str) -> bytes | None:
        return await self._storage.get(storage_path)

    async def delete_file(self, storage_path: str) -> None:
        await self._storage.delete(storage_path)
