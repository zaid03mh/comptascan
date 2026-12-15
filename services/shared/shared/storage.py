"""Stockage objet des justificatifs : MinIO (S3) en production, disque local en développement.

Le backend est choisi par ``STORAGE_BACKEND`` (``minio`` ou ``local``). boto3 étant synchrone,
les appels S3 sont exécutés dans un thread pour ne pas bloquer la boucle asyncio.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from .logging import get_logger

logger = get_logger(__name__)


class ObjectStorage:
    def __init__(
        self,
        backend: str,
        local_path: str,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        secure: bool = False,
    ) -> None:
        self.backend = backend.lower()
        self.bucket = bucket
        self.local_path = Path(local_path)
        self._client: Any = None
        self._bucket_ready = False

        if self.backend == "minio":
            import boto3
            from botocore.config import Config

            scheme = "https" if secure else "http"
            self._client = boto3.client(
                "s3",
                endpoint_url=f"{scheme}://{endpoint}",
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                region_name="us-east-1",
                config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
            )
        else:
            self.local_path.mkdir(parents=True, exist_ok=True)

    # ── Local ────────────────────────────────────────

    def _local_file(self, key: str) -> Path | None:
        base = self.local_path.resolve()
        target = (self.local_path / key).resolve()
        # Empêche toute sortie du dossier de stockage (path traversal)
        return target if target.is_relative_to(base) else None

    # ── MinIO / S3 ───────────────────────────────────

    def _ensure_bucket(self) -> None:
        if self._bucket_ready:
            return
        from botocore.exceptions import ClientError

        try:
            self._client.head_bucket(Bucket=self.bucket)
        except ClientError:
            self._client.create_bucket(Bucket=self.bucket)
            logger.info("storage_bucket_created", bucket=self.bucket)
        self._bucket_ready = True

    def _put(self, key: str, content: bytes, content_type: str) -> None:
        self._ensure_bucket()
        self._client.put_object(Bucket=self.bucket, Key=key, Body=content, ContentType=content_type)

    def _get(self, key: str) -> bytes | None:
        from botocore.exceptions import ClientError

        try:
            response = self._client.get_object(Bucket=self.bucket, Key=key)
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in ("NoSuchKey", "404", "NoSuchBucket"):
                return None
            raise
        return response["Body"].read()

    # ── API publique ─────────────────────────────────

    async def put(self, key: str, content: bytes, content_type: str = "image/jpeg") -> None:
        if self.backend == "minio":
            await asyncio.to_thread(self._put, key, content, content_type)
        else:
            target = self._local_file(key)
            if target is None:
                raise ValueError(f"Clé de stockage invalide : {key}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        logger.info("file_stored", backend=self.backend, key=key, bytes=len(content))

    async def get(self, key: str) -> bytes | None:
        if self.backend == "minio":
            return await asyncio.to_thread(self._get, key)
        target = self._local_file(key)
        if target is not None and target.is_file():
            return target.read_bytes()
        return None

    async def delete(self, key: str) -> None:
        """Supprime un fichier (aucune erreur s'il n'existe plus)."""
        if self.backend == "minio":
            await asyncio.to_thread(self._client.delete_object, Bucket=self.bucket, Key=key)
        else:
            target = self._local_file(key)
            if target is not None:
                target.unlink(missing_ok=True)
        logger.info("file_deleted", backend=self.backend, key=key)
