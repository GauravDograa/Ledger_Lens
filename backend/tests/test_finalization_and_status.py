from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import pytest

from app.application.use_cases.finalize_processing import build_observability, persist_completed_job
from app.application.use_cases.get_job_status import GetJobStatusUseCase
from app.domain.entities.audit import AuditEvent
from app.domain.entities.document import Document
from app.domain.entities.extraction_result import ExtractionResult
from app.domain.entities.job import Job
from app.domain.entities.validation import ValidationFinding
from app.domain.enums import DocType, JobStatus


@dataclass
class FakeDocuments:
    items: dict[str, Document]

    async def get(self, doc_id: str) -> Document | None:
        return self.items.get(doc_id)

    async def update(self, doc: Document) -> None:
        self.items[doc.id] = doc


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
class FakeExtractions:
    items: list[ExtractionResult] = field(default_factory=list)

    async def add(self, result: ExtractionResult) -> None:
        self.items.append(result)

    async def get_by_job(self, job_id: str) -> ExtractionResult | None:
        for item in self.items:
            if item.job_id == job_id:
                return item
        return None


@dataclass
class FakeFindings:
    items: list[tuple[str, list[ValidationFinding]]] = field(default_factory=list)

    async def add_many(self, extraction_id: str, findings: list[ValidationFinding]) -> None:
        self.items.append((extraction_id, findings))


@dataclass
class FakeAudit:
    items: list[AuditEvent] = field(default_factory=list)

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
                "job-1": Job(
                    id="job-1",
                    document_id="doc-1",
                    status=JobStatus.RUNNING,
                    trace_id="trace-1",
                    started_at=datetime.now(timezone.utc),
                )
            }
        )
        self.extractions = FakeExtractions()
        self.findings = FakeFindings()
        self.audit = FakeAudit()

    async def __aenter__(self) -> "FakeUow":
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        return None


@pytest.mark.asyncio
async def test_persist_completed_job_saves_result_and_observability() -> None:
    uow = FakeUow()
    state = {
        "trace_id": "trace-1",
        "doc_type": "gst_invoice",
        "classifier_confidence": 0.93,
        "supervisor_confidence": 0.93,
        "overall_confidence": 0.97,
        "final_json": {
            "doc_type": "gst_invoice",
            "schema_version": "gst_invoice_v1",
            "payload": {"invoice_number": "INV-1"},
        },
        "findings": [{"rule_id": "ok", "severity": "info", "message": "OK"}],
        "steps": [{"node": "classifier", "latency_ms": 10}, {"node": "validation", "latency_ms": 20}],
        "validation_tool_results": [{"source": "gstin_lookup", "status": "active"}],
        "supervisor_plan": {"specialists": ["gst_invoice_extractor"]},
    }

    completed = await persist_completed_job(
        uow_factory=lambda: uow,
        job_id="job-1",
        final_state=state,
        finalized_by="auto",
    )

    assert completed is True
    assert uow.jobs.items["job-1"].status is JobStatus.COMPLETED
    assert uow.documents.items["doc-1"].doc_type is DocType.GST_INVOICE
    assert uow.extractions.items[0].payload["payload"]["invoice_number"] == "INV-1"
    assert uow.jobs.items["job-1"].metadata["observability"]["latency_ms_total"] == 30
    assert uow.jobs.items["job-1"].metadata["observability"]["mcp_tools"][0]["source"] == "gstin_lookup"


@pytest.mark.asyncio
async def test_get_job_status_exposes_review_and_observability_metadata() -> None:
    uow = FakeUow()
    job = uow.jobs.items["job-1"]
    job.status = JobStatus.AWAITING_REVIEW
    job.metadata = {
        "human_review": {"reasons": ["overall_confidence=0.70 below auto approval threshold"]},
        "observability": build_observability(
            {
                "trace_id": "trace-1",
                "steps": [{"node": "validation", "latency_ms": 7}],
                "findings": [{"severity": "error"}],
            }
        ),
    }
    uow.documents.items["doc-1"].doc_type = DocType.GST_INVOICE

    result = await GetJobStatusUseCase(uow_factory=lambda: uow).execute("job-1")

    assert result is not None
    assert result.requires_human_review is True
    assert result.human_review_reason == "overall_confidence=0.70 below auto approval threshold"
    assert result.observability is not None
    assert result.observability["finding_counts"]["error"] == 1

@pytest.mark.asyncio
async def test_persist_completed_job_is_idempotent() -> None:
    uow = FakeUow()
    state = {
        "trace_id": "trace-1",
        "doc_type": "gst_invoice",
        "overall_confidence": 0.98,
        "final_json": {
            "doc_type": "gst_invoice",
            "schema_version": "gst_invoice_v1",
            "payload": {"invoice_number": "INV-1"},
        },
        "steps": [],
        "findings": [],
    }

    first = await persist_completed_job(
        uow_factory=lambda: uow,
        job_id="job-1",
        final_state=state,
        finalized_by="auto",
    )
    second = await persist_completed_job(
        uow_factory=lambda: uow,
        job_id="job-1",
        final_state=state,
        finalized_by="auto",
    )

    assert first is True
    assert second is True
    assert len(uow.extractions.items) == 1
    assert uow.jobs.items["job-1"].metadata["finalization"]["idempotent_replay"] is True
