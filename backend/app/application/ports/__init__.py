"""Ports — abstract interfaces the application depends on. Adapters implement these.

Keep this file dependency-free (no fastapi/sqlalchemy/minio imports).
"""

from .object_store import ObjectStore
from .llm import LLM, LLMMessage, LLMRole, LLMUsage
from .ocr import OCRPipeline, OCRPage, OCRBlock, OCRRegion
from .vector_store import VectorStore
from .repository import (
    DocumentRepository,
    JobRepository,
    ExtractionResultRepository,
    ValidationFindingRepository,
    AuditRepository,
    UnitOfWork,
)
from .queue import JobQueue, EnqueueHandle

__all__ = [
    "ObjectStore",
    "LLM",
    "LLMMessage",
    "LLMRole",
    "LLMUsage",
    "OCRPipeline",
    "OCRPage",
    "OCRBlock",
    "OCRRegion",
    "VectorStore",
    "DocumentRepository",
    "JobRepository",
    "ExtractionResultRepository",
    "ValidationFindingRepository",
    "AuditRepository",
    "UnitOfWork",
    "JobQueue",
    "EnqueueHandle",
]
