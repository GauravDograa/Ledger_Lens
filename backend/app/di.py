"""Composition root — the *only* file that knows how to construct concrete adapters.

Workers and the API call `build_*` helpers; nothing else instantiates MinIO,
Postgres, or Ollama directly.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from app.agents.base import AgentContext
from app.application.ports.queue import JobQueue
from app.application.ports.repository import UnitOfWork
from app.settings import get_settings

logger = logging.getLogger(__name__)


# ---------- Lazily-initialized singletons ----------

_storage: Any = None
_queue: Any = None
_progress: Any = None
_ocr: Any = None
_llm: Any = None
_graph: Any = None
_uow_factory: Any = None
_checkpointer: Any = None


def _build_storage() -> Any:
    from app.infrastructure.object_store import MinIOStore

    s = get_settings()
    return MinIOStore(
        endpoint=s.minio_endpoint,
        access_key=s.minio_access_key,
        secret_key=s.minio_secret_key,
        bucket=s.minio_bucket,
        secure=s.minio_secure,
        public_endpoint=s.minio_public_endpoint,
    )


def _build_queue() -> Any:
    from app.infrastructure.queue import RQJobQueue

    s = get_settings()
    return RQJobQueue(redis_url=s.redis_url, queue_name=s.rq_queue)


def _build_progress() -> Any:
    from app.infrastructure.queue import RedisProgress

    s = get_settings()
    return RedisProgress(redis_url=s.redis_url)


def _build_ocr() -> Any:
    from app.infrastructure.ocr import OCROcrPipeline

    return OCROcrPipeline()


def _build_llm() -> Any:
    from app.infrastructure.llm import OllamaLLM

    s = get_settings()
    return OllamaLLM(base_url=s.ollama_base, default_timeout_s=s.ollama_timeout_s)


def _build_uow_factory():
    from app.infrastructure.persistence import SqlAlchemyUnitOfWork

    def factory() -> UnitOfWork:
        return SqlAlchemyUnitOfWork()

    return factory


def _build_graph() -> Any:
    from app.graph.checkpointer import RedisCheckpointerShim
    from app.graph.graph import build_graph

    s = get_settings()
    cp = RedisCheckpointerShim(redis_url=s.redis_url).backend
    return build_graph(checkpointer=cp)


def get_storage() -> Any:
    global _storage
    if _storage is None:
        _storage = _build_storage()
    return _storage


def get_queue() -> Any:
    global _queue
    if _queue is None:
        _queue = _build_queue()
    return _queue


def get_progress() -> Any:
    global _progress
    if _progress is None:
        _progress = _build_progress()
    return _progress


def get_ocr() -> Any:
    global _ocr
    if _ocr is None:
        _ocr = _build_ocr()
    return _ocr


def get_llm() -> Any:
    global _llm
    if _llm is None:
        _llm = _build_llm()
    return _llm


def get_uow_factory():
    global _uow_factory
    if _uow_factory is None:
        _uow_factory = _build_uow_factory()
    return _uow_factory


def get_graph_singleton() -> Any:
    global _graph
    if _graph is None:
        _graph = _build_graph()
        logger.info("LangGraph singleton compiled")
    return _graph


# ---------- Use-case factories ----------

def build_upload_use_case():
    from app.application.use_cases import UploadDocumentUseCase

    s = get_settings()
    return UploadDocumentUseCase(
        storage=get_storage(),
        queue=get_queue(),
        uow_factory=get_uow_factory(),
        api_prefix=s.api_prefix,
    )


def build_get_status_use_case():
    from app.application.use_cases import GetJobStatusUseCase

    return GetJobStatusUseCase(uow_factory=get_uow_factory())


def build_get_result_use_case():
    from app.application.use_cases import GetJobResultUseCase

    return GetJobResultUseCase(uow_factory=get_uow_factory())


def build_list_jobs_use_case():
    from app.application.use_cases import ListJobsUseCase

    return ListJobsUseCase(uow_factory=get_uow_factory())


def build_operational_metrics_use_case():
    from app.application.use_cases import GetOperationalMetricsUseCase

    return GetOperationalMetricsUseCase(uow_factory=get_uow_factory())


def build_resume_job_use_case():
    from app.application.use_cases import ResumeJobUseCase

    return ResumeJobUseCase(uow_factory=get_uow_factory(), queue=get_queue())


def build_submit_review_use_case():
    from app.application.use_cases import SubmitHumanReviewUseCase

    return SubmitHumanReviewUseCase(uow_factory=get_uow_factory(), settings=get_settings())


def build_process_use_case():
    from app.application.use_cases import ProcessDocumentUseCase

    return ProcessDocumentUseCase(
        storage=get_storage(),
        uow_factory=get_uow_factory(),
        progress=get_progress(),
        settings=get_settings(),
        graph=get_graph_singleton(),
    )


# ---------- Agent context factory ----------

def build_agent_context(*, job_id: str, document_id: str, trace_id: str | None = None) -> AgentContext:
    return AgentContext(
        job_id=job_id,
        document_id=document_id,
        trace_id=trace_id or str(uuid.uuid4()),
        settings=get_settings(),
        llm=get_llm(),
        ocr=get_ocr(),
        storage=get_storage(),
        progress=get_progress(),
        uow_factory=get_uow_factory(),
    )


# ---------- Reset for tests ----------

def reset_di() -> None:
    global _storage, _queue, _progress, _ocr, _llm, _graph, _uow_factory, _checkpointer
    _storage = _queue = _progress = _ocr = _llm = _graph = _uow_factory = _checkpointer = None
