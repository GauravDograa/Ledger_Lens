"""Repository implementations (SQLAlchemy 2.0 async)."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.audit import AuditEvent
from app.domain.entities.document import Document
from app.domain.entities.extraction_result import ExtractionResult
from app.domain.entities.job import Job
from app.domain.entities.validation import ValidationFinding

from .mappers import (
    audit_to_orm,
    document_to_orm,
    extraction_to_orm,
    finding_to_orm,
    job_to_orm,
    orm_to_audit,
    orm_to_document,
    orm_to_extraction,
    orm_to_finding,
    orm_to_job,
)
from .models import (
    AuditLogORM,
    DocumentORM,
    ExtractionResultORM,
    JobORM,
    ValidationFindingORM,
)


class DocumentRepositoryImpl:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def add(self, doc: Document) -> None:
        self._s.add(document_to_orm(doc))
        await self._s.flush()

    async def get(self, doc_id: str) -> Document | None:
        o = await self._s.get(DocumentORM, doc_id)
        return orm_to_document(o) if o else None

    async def get_by_sha(self, sha256: str) -> Document | None:
        stmt = select(DocumentORM).where(DocumentORM.sha256 == sha256)
        r = await self._s.execute(stmt)
        o = r.scalar_one_or_none()
        return orm_to_document(o) if o else None

    async def update(self, doc: Document) -> None:
        o = await self._s.get(DocumentORM, doc.id)
        if not o:
            return
        o.doc_type = doc.doc_type.value if doc.doc_type else None
        o.classifier_confidence = doc.classifier_confidence
        o.extra = doc.metadata or {}
        await self._s.flush()


class JobRepositoryImpl:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def add(self, job: Job) -> None:
        self._s.add(job_to_orm(job))
        await self._s.flush()

    async def get(self, job_id: str) -> Job | None:
        o = await self._s.get(JobORM, job_id)
        return orm_to_job(o) if o else None

    async def list(
        self, *, status: str | None = None, page: int = 1, page_size: int = 20
    ) -> tuple[list[Job], int]:
        page = max(1, page)
        page_size = max(1, min(100, page_size))
        stmt = select(JobORM).order_by(JobORM.created_at.desc())
        cnt_stmt = select(func.count()).select_from(JobORM)
        if status:
            stmt = stmt.where(JobORM.status == status)
            cnt_stmt = cnt_stmt.where(JobORM.status == status)
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        rows = (await self._s.execute(stmt)).scalars().all()
        total = (await self._s.execute(cnt_stmt)).scalar_one()
        return [orm_to_job(o) for o in rows], int(total)

    async def count_by_status(self) -> dict[str, int]:
        stmt = select(JobORM.status, func.count()).group_by(JobORM.status)
        rows = (await self._s.execute(stmt)).all()
        return {str(status): int(count) for status, count in rows}


    async def update(self, job: Job) -> None:
        o = await self._s.get(JobORM, job.id)
        if not o:
            return
        o.status = job.status.value
        o.current_node = job.current_node
        o.progress_pct = job.progress_pct
        o.error = job.error
        o.started_at = job.started_at
        o.finished_at = job.finished_at
        o.trace_id = job.trace_id
        o.extra = job.metadata or {}
        await self._s.flush()


class ExtractionResultRepositoryImpl:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def add(self, result: ExtractionResult) -> None:
        self._s.add(extraction_to_orm(result))
        await self._s.flush()

    async def get_by_job(self, job_id: str) -> ExtractionResult | None:
        stmt = select(ExtractionResultORM).where(ExtractionResultORM.job_id == job_id)
        r = await self._s.execute(stmt)
        o = r.scalar_one_or_none()
        if not o:
            return None
        result = orm_to_extraction(o)
        # eagerly load findings
        result.findings = await self._findings_for(o.id)
        return result

    async def get_by_document(self, doc_id: str) -> list[ExtractionResult]:
        stmt = (
            select(ExtractionResultORM)
            .where(ExtractionResultORM.document_id == doc_id)
            .order_by(ExtractionResultORM.created_at.desc())
        )
        rows = (await self._s.execute(stmt)).scalars().all()
        return [orm_to_extraction(o) for o in rows]

    async def _findings_for(self, extraction_id: str) -> list[ValidationFinding]:
        stmt = select(ValidationFindingORM).where(ValidationFindingORM.extraction_id == extraction_id)
        rows = (await self._s.execute(stmt)).scalars().all()
        return [orm_to_finding(o) for o in rows]


class ValidationFindingRepositoryImpl:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def add_many(self, extraction_id: str, findings: list[ValidationFinding]) -> None:
        for f in findings:
            self._s.add(finding_to_orm(extraction_id, f))
        await self._s.flush()

    async def list_by_extraction(self, extraction_id: str) -> list[ValidationFinding]:
        stmt = select(ValidationFindingORM).where(ValidationFindingORM.extraction_id == extraction_id)
        rows = (await self._s.execute(stmt)).scalars().all()
        return [orm_to_finding(o) for o in rows]


class AuditRepositoryImpl:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def add(self, event: AuditEvent) -> None:
        self._s.add(audit_to_orm(event))
        await self._s.flush()

    async def list_recent(
        self, limit: int = 50, document_id: str | None = None, job_id: str | None = None
    ) -> list[AuditEvent]:
        stmt = select(AuditLogORM).order_by(AuditLogORM.created_at.desc()).limit(limit)
        if document_id:
            stmt = stmt.where(AuditLogORM.document_id == document_id)
        if job_id:
            stmt = stmt.where(AuditLogORM.job_id == job_id)
        rows = (await self._s.execute(stmt)).scalars().all()
        return [orm_to_audit(o) for o in rows]
