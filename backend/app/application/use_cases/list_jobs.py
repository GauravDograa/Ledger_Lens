"""ListJobsUseCase — paginated job listing."""

from __future__ import annotations

import logging
from typing import Any

from app.application.dtos.jobs import JobListResponse, JobStatusResponse
from app.domain.enums import DocType

logger = logging.getLogger(__name__)


class ListJobsUseCase:
    def __init__(self, *, uow_factory: Any) -> None:
        self._uow_factory = uow_factory

    async def execute(
        self, *, status: str | None = None, page: int = 1, page_size: int = 20
    ) -> JobListResponse:
        async with self._uow_factory() as uow:
            items, total = await uow.jobs.list(status=status, page=page, page_size=page_size)
            # hydrate docs for doc_type/confidence
            doc_ids = {j.document_id for j in items}
            docs = {d.id: d for d in [await uow.documents.get(did) for did in doc_ids] if d}
            result = []
            for j in items:
                d = docs.get(j.document_id)
                result.append(
                    JobStatusResponse(
                        id=j.id,
                        document_id=j.document_id,
                        status=j.status,
                        current_node=j.current_node,
                        progress_pct=j.progress_pct,
                        doc_type=DocType(d.doc_type) if d and d.doc_type else None,
                        classifier_confidence=d.classifier_confidence if d else None,
                        error=j.error,
                        started_at=j.started_at,
                        finished_at=j.finished_at,
                        created_at=j.created_at,
                        updated_at=j.updated_at,
                        trace_id=j.trace_id,
                        observability=(j.metadata or {}).get("observability"),
                        requires_human_review=j.status.value == "awaiting_review",
                        human_review_reason="; ".join((j.metadata or {}).get("human_review", {}).get("reasons", [])) or None,
                    )
                )
            return JobListResponse(items=result, page=page, page_size=page_size, total=total)

