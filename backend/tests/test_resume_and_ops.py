from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import pytest

from app.application.use_cases.get_operational_metrics import GetOperationalMetricsUseCase
from app.application.use_cases.resume_job import PROCESS_JOB, ResumeJobUseCase
from app.domain.entities.audit import AuditEvent
from app.domain.entities.document import Document
from app.domain.entities.job import Job
from app.domain.enums import JobStatus


@dataclass
class FakeDocuments:
    items: dict[str, Document]

    async def get(self, doc_id: str) -> Document | None:
        return self.items.get(doc_id)


@dataclass
class FakeJobs:
    items: dict[str, Job]

    async def get(self, job_id: str) -> Job | None:
        return self.items.get(job_id)

    async def update(self, job: Job) -> None:
        self.items[job.id] = job

    async def count_by_status(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for job in self.items.values():
            counts[job.status.value] = counts.get(job.status.value, 0) + 1
        return counts


@dataclass
class FakeAudit:
    items: list[AuditEvent]

    async def add(self, event: AuditEvent) -> None:
        self.items.append(event)


class FakeUow:
    def __init__(self) -> None:
        self.documents = FakeDocuments(
            {
                "doc-1": Document(
                    id="doc-1",
                    object_key="raw/doc-1.pdf",
                    original_filename="invoice.pdf",
                    mime_type="application/pdf",
                    size_bytes=100,
                    sha256="abc",
                )
            }
        )
        self.jobs = FakeJobs(
            {
                "failed": Job(
                    id="failed",
                    document_id="doc-1",
                    status=JobStatus.FAILED,
                    error="worker crashed",
                    finished_at=datetime.now(timezone.utc),
                ),
                "review": Job(
                    id="review",
                    document_id="doc-1",
                    status=JobStatus.AWAITING_REVIEW,
                    metadata={"human_review": {"reasons": ["validation has blocking errors"]}},
                ),
                "running": Job(id="running", document_id="doc-1", status=JobStatus.RUNNING),
                "done": Job(id="done", document_id="doc-1", status=JobStatus.COMPLETED),
            }
        )
        self.audit = FakeAudit([])

    async def __aenter__(self) -> "FakeUow":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        return None


class FakeQueue:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def enqueue(self, fn_name: str, job_id: str):
        self.calls.append((fn_name, job_id))


@pytest.mark.asyncio
async def test_resume_failed_job_requeues_same_job_id() -> None:
    uow = FakeUow()
    queue = FakeQueue()

    result = await ResumeJobUseCase(uow_factory=lambda: uow, queue=queue).execute("failed")

    assert result is not None
    assert result.status is JobStatus.QUEUED
    assert result.current_node == "resume_queued"
    assert uow.jobs.items["failed"].error is None
    assert uow.jobs.items["failed"].metadata["resume_attempts"] == 1
    assert queue.calls == [(PROCESS_JOB, "failed")]
    assert uow.audit.items[0].event == "job.resume_requested"


@pytest.mark.asyncio
async def test_resume_does_not_bypass_human_review() -> None:
    uow = FakeUow()
    queue = FakeQueue()

    result = await ResumeJobUseCase(uow_factory=lambda: uow, queue=queue).execute("review")

    assert result is not None
    assert result.status is JobStatus.AWAITING_REVIEW
    assert result.requires_human_review is True
    assert result.human_review_reason == "validation has blocking errors"
    assert queue.calls == []


@pytest.mark.asyncio
async def test_operational_metrics_counts_status_pressure() -> None:
    uow = FakeUow()

    result = await GetOperationalMetricsUseCase(uow_factory=lambda: uow).execute()

    assert result.jobs_by_status["failed"] == 1
    assert result.jobs_by_status["awaiting_review"] == 1
    assert result.active_jobs == 1
    assert result.review_backlog == 1
    assert result.failed_jobs == 1
