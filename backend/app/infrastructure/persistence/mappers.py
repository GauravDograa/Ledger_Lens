"""ORM <-> domain entity mappers."""

from __future__ import annotations

from app.domain.entities.audit import AuditEvent
from app.domain.entities.document import Document
from app.domain.entities.extraction_result import ExtractionResult
from app.domain.entities.job import Job
from app.domain.entities.validation import ValidationFinding
from app.domain.enums import DocType, JobStatus, Severity

from .models import (
    AuditLogORM,
    DocumentORM,
    ExtractionResultORM,
    JobORM,
    ValidationFindingORM,
)


# ---------- Document ----------

def document_to_orm(d: Document) -> DocumentORM:
    return DocumentORM(
        id=d.id,
        object_key=d.object_key,
        original_filename=d.original_filename,
        mime_type=d.mime_type,
        size_bytes=d.size_bytes,
        sha256=d.sha256,
        doc_type=d.doc_type.value if d.doc_type else None,
        classifier_confidence=d.classifier_confidence,
        created_at=d.created_at,
        updated_at=d.updated_at,
        extra=d.metadata or {},
    )


def orm_to_document(o: DocumentORM) -> Document:
    return Document(
        id=o.id,
        object_key=o.object_key,
        original_filename=o.original_filename,
        mime_type=o.mime_type,
        size_bytes=o.size_bytes,
        sha256=o.sha256,
        doc_type=DocType(o.doc_type) if o.doc_type else None,
        classifier_confidence=o.classifier_confidence,
        created_at=o.created_at,
        updated_at=o.updated_at,
        metadata=o.extra or {},
    )


# ---------- Job ----------

def job_to_orm(j: Job) -> JobORM:
    return JobORM(
        id=j.id,
        document_id=j.document_id,
        status=j.status.value,
        current_node=j.current_node,
        progress_pct=j.progress_pct,
        error=j.error,
        started_at=j.started_at,
        finished_at=j.finished_at,
        created_at=j.created_at,
        updated_at=j.updated_at,
        trace_id=j.trace_id,
        extra=j.metadata or {},
    )


def orm_to_job(o: JobORM) -> Job:
    return Job(
        id=o.id,
        document_id=o.document_id,
        status=JobStatus(o.status),
        current_node=o.current_node,
        progress_pct=o.progress_pct or 0,
        error=o.error,
        started_at=o.started_at,
        finished_at=o.finished_at,
        created_at=o.created_at,
        updated_at=o.updated_at,
        trace_id=o.trace_id,
        metadata=o.extra or {},
    )


# ---------- Extraction result ----------

def extraction_to_orm(e: ExtractionResult) -> ExtractionResultORM:
    return ExtractionResultORM(
        id=e.id,
        document_id=e.document_id,
        job_id=e.job_id,
        schema_version=e.schema_version,
        payload=e.payload,
        overall_confidence=e.overall_confidence,
        auto_approved=e.auto_approved,
        finalized_by=e.finalized_by,
        created_at=e.created_at,
    )


def orm_to_extraction(o: ExtractionResultORM) -> ExtractionResult:
    return ExtractionResult(
        id=o.id,
        document_id=o.document_id,
        job_id=o.job_id,
        schema_version=o.schema_version,
        payload=o.payload or {},
        overall_confidence=o.overall_confidence,
        auto_approved=o.auto_approved,
        finalized_by=o.finalized_by,
        created_at=o.created_at,
        findings=[],
        metadata={},
    )


# ---------- Finding ----------

def finding_to_orm(extraction_id: str, f: ValidationFinding) -> ValidationFindingORM:
    return ValidationFindingORM(
        extraction_id=extraction_id,
        rule_id=f.rule_id,
        severity=f.severity.value,
        message=f.message,
        field=f.field,
        expected=f.expected,
        actual=f.actual,
    )


def orm_to_finding(o: ValidationFindingORM) -> ValidationFinding:
    return ValidationFinding(
        rule_id=o.rule_id,
        severity=Severity(o.severity),
        message=o.message,
        field=o.field,
        expected=o.expected,
        actual=o.actual,
        details={},
    )


# ---------- Audit ----------

def audit_to_orm(a: AuditEvent) -> AuditLogORM:
    return AuditLogORM(
        document_id=a.document_id,
        job_id=a.job_id,
        actor=a.actor,
        event=a.event,
        payload=a.payload or {},
        trace_id=a.trace_id,
        created_at=a.created_at,
    )


def orm_to_audit(o: AuditLogORM) -> AuditEvent:
    return AuditEvent(
        actor=o.actor,
        event=o.event,
        document_id=o.document_id,
        job_id=o.job_id,
        payload=o.payload or {},
        trace_id=o.trace_id,
        created_at=o.created_at,
    )
