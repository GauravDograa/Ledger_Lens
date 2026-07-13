"""Audit event — one row per meaningful state change."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class AuditEvent:
    actor: str
    event: str
    document_id: Optional[str] = None
    job_id: Optional[str] = None
    payload: dict = field(default_factory=dict)
    trace_id: Optional[str] = None
    created_at: Optional[datetime] = None
