"""Operational endpoints for production dashboards."""

from __future__ import annotations

from fastapi import APIRouter

from app.application.dtos.ops import OperationalMetricsResponse
from app.di import build_operational_metrics_use_case

router = APIRouter(prefix="/ops", tags=["ops"])


@router.get("/metrics", response_model=OperationalMetricsResponse)
async def operational_metrics() -> OperationalMetricsResponse:
    use_case = build_operational_metrics_use_case()
    return await use_case.execute()
