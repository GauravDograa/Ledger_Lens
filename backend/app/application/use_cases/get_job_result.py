"""GetJobResultUseCase — load extraction + findings."""

from __future__ import annotations

import logging
from typing import Any

from app.application.dtos.jobs import FindingDTO, JobResultResponse
from app.domain.enums import DocType, Severity

logger = logging.getLogger(__name__)


class GetJobResultUseCase:
    def __init__(self, *, uow_factory: Any) -> None:
        self._uow_factory = uow_factory

    async def execute(self, job_id: str) -> JobResultResponse | None:
        async with self._uow_factory() as uow:
            job = await uow.jobs.get(job_id)
            if not job:
                return None
            res = await uow.extractions.get_by_job(job_id)
            if not res:
                return None
            doc = await uow.documents.get(job.document_id)
            doc_type = DocType(res.payload.get("doc_type") or (doc.doc_type if doc else "unknown") or "unknown")
            findings = [
                FindingDTO(
                    rule_id=f.rule_id,
                    severity=f.severity,
                    message=f.message,
                    field=f.field,
                    expected=f.expected,
                    actual=f.actual,
                )
                for f in res.findings
            ]
            return JobResultResponse(
                job_id=job_id,
                document_id=job.document_id,
                doc_type=doc_type,
                schema_version=res.schema_version,
                payload=res.payload.get("payload", {}),
                findings=findings,
                overall_confidence=res.overall_confidence,
                auto_approved=res.auto_approved,
                finalized_by=res.finalized_by,
                finalized_at=res.created_at,
            )
