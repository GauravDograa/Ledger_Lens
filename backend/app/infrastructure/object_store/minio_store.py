"""MinIO object store adapter."""

from __future__ import annotations

import io
import logging

from minio import Minio
from minio.error import S3Error

from app.application.ports.object_store import ObjectStore

logger = logging.getLogger(__name__)


class MinIOStore:
    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        secure: bool = False,
        public_endpoint: str | None = None,
    ) -> None:
        self._bucket = bucket
        self._client = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=secure)
        self._public_endpoint = public_endpoint or endpoint
        # Only the public client (returned to clients via presigned URL) uses the
        # external endpoint; signing uses the in-cluster one.
        self._public_client = (
            Minio(self._public_endpoint, access_key=access_key, secret_key=secret_key, secure=secure)
            if public_endpoint and public_endpoint != endpoint
            else self._client
        )
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        try:
            if not self._client.bucket_exists(self._bucket):
                self._client.make_bucket(self._bucket)
                logger.info("created minio bucket: %s", self._bucket)
        except S3Error as e:
            logger.warning("minio bucket check failed: %s", e)

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        stream = io.BytesIO(data)
        self._client.put_object(
            self._bucket, key, stream, length=len(data), content_type=content_type
        )
        return key

    def get_bytes(self, key: str) -> bytes:
        resp = self._client.get_object(self._bucket, key)
        try:
            return resp.read()
        finally:
            resp.close()
            resp.release_conn()

    def exists(self, key: str) -> bool:
        try:
            self._client.stat_object(self._bucket, key)
            return True
        except S3Error:
            return False

    def delete(self, key: str) -> None:
        self._client.remove_object(self._bucket, key)

    def presigned_get_url(self, key: str, expires_seconds: int = 600) -> str:
        return self._public_client.presigned_get_object(self._bucket, key, expires=expires_seconds)
