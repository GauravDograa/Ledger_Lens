"""ExtractionResult — persistence view of a finalized extraction."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class ExtractionResult:
    id: str
    document_id: str
    job_id: str
    schema_version: str
    payload: dict
    overall_confidence: float
    auto_approved: bool
    finalized_by: str  # 'auto' | 'human'
    created_at: Optional[datetime] = None
    findings: list["ValidationFinding"] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
