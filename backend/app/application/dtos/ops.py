"""Operational metrics DTOs."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class OperationalMetricsResponse(BaseModel):
    generated_at: datetime
    jobs_by_status: dict[str, int] = Field(default_factory=dict)
    active_jobs: int
    review_backlog: int
    failed_jobs: int
