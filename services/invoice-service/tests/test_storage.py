"""Tests du stockage objet (backend MinIO simulé, backend local)."""

from __future__ import annotations

import io

import pytest
from botocore.exceptions import ClientError
from shared.storage import ObjectStorage


class FakeS3Client:
    """Client S3 minimal en mémoire (mêmes méthodes que boto3)."""

    def __init__(self) -> None:
        self.buckets: dict[str, dict[str, bytes]] = {}

    def head_bucket(self, Bucket: str) -> None:
        if Bucket not in self.buckets:
            raise ClientError({"Error": {"Code": "404"}}, "HeadBucket")

    def create_bucket(self, Bucket: str) -> None:
        self.buckets[Bucket] = {}

    def put_object(self, Bucket: str, Key: str, Body: bytes, ContentType: str) -> None:
        self.buckets[Bucket][Key] = Body

    def get_object(self, Bucket: str, Key: str) -> dict:
        try:
            return {"Body": io.BytesIO(self.buckets[Bucket][Key])}
        except KeyError:
            raise ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject") from None


@pytest.mark.asyncio
async def test_minio_backend_creates_bucket_and_roundtrips():
    storage = ObjectStorage(
        backend="minio",
        local_path="unused",
        endpoint="minio:9000",
        access_key="k",
        secret_key="s",
        bucket="factures",
    )
    fake = FakeS3Client()
    storage._client = fake

    await storage.put("cab/cli/2026/11/f.jpg", b"IMAGE", "image/jpeg")
    assert "factures" in fake.buckets
    assert await storage.get("cab/cli/2026/11/f.jpg") == b"IMAGE"
    assert await storage.get("cab/cli/absent.jpg") is None


@pytest.mark.asyncio
async def test_local_backend_blocks_path_traversal(tmp_path):
    storage = ObjectStorage(
        backend="local",
        local_path=str(tmp_path / "store"),
        endpoint="",
        access_key="",
        secret_key="",
        bucket="factures",
    )
    (tmp_path / "secret.txt").write_text("secret")
    assert await storage.get("../secret.txt") is None
    with pytest.raises(ValueError):
        await storage.put("../evil.jpg", b"x")
