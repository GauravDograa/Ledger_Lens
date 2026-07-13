"""Job entity — work unit tracking for an asynchronous document processing run."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from ..enums import JobStatus


@dataclass
class Job:
    id: str
    document_id: str
    status: JobStatus = JobStatus.QUEUED
    current_node: Optional[str] = None
    progress_pct: int = 0
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    trace_id: Optional[str] = None
    metadata: dict = field(default_factory=dict)
