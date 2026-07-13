"""Job status / result / listing DTOs."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field

from ...domain.enums import DocType, JobStatus, Severity


class JobStatusResponse(BaseModel):
    id: str
    document_id: str
    status: JobStatus
    current_node: Optional[str] = None
    progress_pct: int = 0
    doc_type: Optional[DocType] = None
    classifier_confidence: Optional[float] = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    trace_id: Optional[str] = None
    observability: Optional[dict[str, Any]] = None
    requires_human_review: bool = False
    human_review_reason: Optional[str] = None


class FindingDTO(BaseModel):
    rule_id: str
    severity: Severity
    message: str
    field: Optional[str] = None
    expected: Any = None
    actual: Any = None


class JobResultResponse(BaseModel):
    job_id: str
    document_id: str
    doc_type: DocType
    schema_version: str
    payload: dict[str, Any]
    findings: list[FindingDTO] = Field(default_factory=list)
    overall_confidence: float
    auto_approved: bool
    finalized_by: str  # 'auto' | 'human'
    finalized_at: Optional[datetime] = None


class JobListResponse(BaseModel):
    items: list[JobStatusResponse]
    page: int
    page_size: int
    total: int

