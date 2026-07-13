"""Vector store port — stub for Phase 2 (semantic search over historical extractions)."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class VectorStore(Protocol):
    def upsert(self, collection: str, id: str, vector: list[float], payload: dict) -> None:
        ...

    def search(self, collection: str, vector: list[float], top_k: int = 5) -> list[dict]:
        ...
