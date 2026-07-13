"""Build lightweight operational metrics for dashboards and readiness checks."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.application.dtos.ops import OperationalMetricsResponse


class GetOperationalMetricsUseCase:
    def __init__(self, *, uow_factory: Any) -> None:
        self._uow_factory = uow_factory

    async def execute(self) -> OperationalMetricsResponse:
        async with self._uow_factory() as uow:
            counts = await uow.jobs.count_by_status()
        active = counts.get("queued", 0) + counts.get("running", 0)
        return OperationalMetricsResponse(
            generated_at=datetime.now(timezone.utc),
            jobs_by_status=counts,
            active_jobs=active,
            review_backlog=counts.get("awaiting_review", 0),
            failed_jobs=counts.get("failed", 0),
        )
