"""Qdrant stub for Phase 2 (semantic search over historical extractions)."""

from __future__ import annotations

import logging
from typing import Any

from app.application.ports.vector_store import VectorStore

logger = logging.getLogger(__name__)


class QdrantStub:
    """In-memory stub. Real Qdrant client wiring lands in Phase 2."""

    def __init__(self) -> None:
        self._store: dict[str, list[tuple[list[float], dict]]] = {}

    def upsert(self, collection: str, id: str, vector: list[float], payload: dict) -> None:
        self._store.setdefault(collection, []).append((vector, {**payload, "id": id}))
        logger.debug("qdrant stub upsert: %s/%s", collection, id)

    def search(self, collection: str, vector: list[float], top_k: int = 5) -> list[dict]:
        return [p for _, p in self._store.get(collection, [])[:top_k]]
