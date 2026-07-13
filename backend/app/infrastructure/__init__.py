"""Infrastructure - concrete adapters for ports.

Adapters are imported lazily so a lightweight module such as the MCP validation
tools does not require optional services like MinIO, Qdrant, or OCR packages at
import time.
"""

from __future__ import annotations

__all__ = [
    "MinIOStore",
    "OllamaLLM",
    "OCROcrPipeline",
    "RQJobQueue",
    "RedisProgress",
    "QdrantStub",
    "SqlAlchemyUnitOfWork",
    "uow_scope",
    "get_engine",
    "get_session_factory",
]


def __getattr__(name: str):
    if name == "MinIOStore":
        from .object_store import MinIOStore

        return MinIOStore
    if name == "OllamaLLM":
        from .llm import OllamaLLM

        return OllamaLLM
    if name == "OCROcrPipeline":
        from .ocr import OCROcrPipeline

        return OCROcrPipeline
    if name in {"RQJobQueue", "RedisProgress"}:
        from .queue import RQJobQueue, RedisProgress

        return {"RQJobQueue": RQJobQueue, "RedisProgress": RedisProgress}[name]
    if name == "QdrantStub":
        from .vector_store import QdrantStub

        return QdrantStub
    if name in {"SqlAlchemyUnitOfWork", "uow_scope", "get_engine", "get_session_factory"}:
        from .persistence import SqlAlchemyUnitOfWork, get_engine, get_session_factory, uow_scope

        return {
            "SqlAlchemyUnitOfWork": SqlAlchemyUnitOfWork,
            "uow_scope": uow_scope,
            "get_engine": get_engine,
            "get_session_factory": get_session_factory,
        }[name]
    raise AttributeError(name)
