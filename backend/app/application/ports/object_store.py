"""Object store port — opaque bytes in/out, used for raw PDFs."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class ObjectStore(Protocol):
    """S3-compatible object store. The platform uses MinIO."""

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        """Upload bytes; returns the storage URI (or just the key)."""
        ...

    def get_bytes(self, key: str) -> bytes:
        """Download bytes by key. Raises KeyError if missing."""
        ...

    def exists(self, key: str) -> bool:
        ...

    def delete(self, key: str) -> None:
        ...

    def presigned_get_url(self, key: str, expires_seconds: int = 600) -> str:
        """Return a time-limited URL the client can GET directly (MinIO only)."""
        ...
