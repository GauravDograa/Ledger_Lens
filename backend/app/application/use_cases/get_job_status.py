"""GetJobStatusUseCase — load job + document, return DTO."""

from __future__ import annotations

import logging
from typing import Any

from app.application.dtos.jobs import JobStatusResponse
from app.domain.enums import DocType

logger = logging.getLogger(__name__)


class GetJobStatusUseCase:
    def __init__(self, *, uow_factory: Any) -> None:
        self._uow_factory = uow_factory

    async def execute(self, job_id: str) -> JobStatusResponse | None:
        async with self._uow_factory() as uow:
            job = await uow.jobs.get(job_id)
            if not job:
                return None
            doc = await uow.documents.get(job.document_id)
            return JobStatusResponse(
                id=job.id,
                document_id=job.document_id,
                status=job.status,
                current_node=job.current_node,
                progress_pct=job.progress_pct,
                doc_type=DocType(doc.doc_type) if doc and doc.doc_type else None,
                classifier_confidence=doc.classifier_confidence if doc else None,
                error=job.error,
                started_at=job.started_at,
                finished_at=job.finished_at,
                created_at=job.created_at,
                updated_at=job.updated_at,
                trace_id=job.trace_id,
                observability=(job.metadata or {}).get("observability"),
                requires_human_review=job.status.value == "awaiting_review",
                human_review_reason="; ".join((job.metadata or {}).get("human_review", {}).get("reasons", [])) or None,
            )

