"""Resume/retry a stuck or failed processing job."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.application.dtos.jobs import JobStatusResponse
from app.domain.entities.audit import AuditEvent
from app.domain.enums import JobStatus


PROCESS_JOB = "app.application.use_cases.process_document.process_document_job"


class ResumeJobUseCase:
    def __init__(self, *, uow_factory: Any, queue: Any) -> None:
        self._uow_factory = uow_factory
        self._queue = queue

    async def execute(self, job_id: str) -> JobStatusResponse | None:
        should_enqueue = False
        response: JobStatusResponse | None = None
        async with self._uow_factory() as uow:
            job = await uow.jobs.get(job_id)
            if not job:
                return None

            if job.status is JobStatus.COMPLETED:
                response = _status_response(job)
            elif job.status is JobStatus.AWAITING_REVIEW:
                md = job.metadata or {}
                response = _status_response(
                    job,
                    requires_human_review=True,
                    human_review_reason="; ".join(md.get("human_review", {}).get("reasons", [])) or None,
                )
            elif job.status in (JobStatus.FAILED, JobStatus.CANCELLED):
                md = dict(job.metadata or {})
                attempts = int(md.get("resume_attempts") or 0) + 1
                md["resume_attempts"] = attempts
                md["last_resumed_at"] = datetime.now(timezone.utc).isoformat()
                job.metadata = md
                job.status = JobStatus.QUEUED
                job.current_node = "resume_queued"
                job.error = None
                job.finished_at = None
                should_enqueue = True
                await uow.jobs.update(job)
                await uow.audit.add(
                    AuditEvent(
                        actor="api",
                        event="job.resume_requested",
                        job_id=job_id,
                        document_id=job.document_id,
                        payload={"resume_attempts": attempts},
                        trace_id=job.trace_id,
                        created_at=datetime.now(timezone.utc),
                    )
                )
                response = _status_response(job)
            else:
                response = _status_response(job)

        if should_enqueue:
            self._queue.enqueue(PROCESS_JOB, job_id)
        return response


def _status_response(
    job: Any,
    *,
    requires_human_review: bool = False,
    human_review_reason: str | None = None,
) -> JobStatusResponse:
    return JobStatusResponse(
        id=job.id,
        document_id=job.document_id,
        status=job.status,
        current_node=job.current_node,
        progress_pct=job.progress_pct,
        error=job.error,
        started_at=job.started_at,
        finished_at=job.finished_at,
        created_at=job.created_at,
        updated_at=job.updated_at,
        trace_id=job.trace_id,
        observability=(job.metadata or {}).get("observability"),
        requires_human_review=requires_human_review,
        human_review_reason=human_review_reason,
    )
