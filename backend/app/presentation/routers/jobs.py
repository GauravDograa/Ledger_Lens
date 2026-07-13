"""Job status / result / list endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query

from app.application.dtos.jobs import JobListResponse, JobResultResponse, JobStatusResponse
from app.di import (
    build_get_result_use_case,
    build_get_status_use_case,
    build_list_jobs_use_case,
    build_resume_job_use_case,
)

router = APIRouter(prefix="/jobs", tags=["jobs"])
logger = logging.getLogger(__name__)


@router.get("", response_model=JobListResponse)
async def list_jobs(
    status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> JobListResponse:
    use_case = build_list_jobs_use_case()
    return await use_case.execute(status=status, page=page, page_size=page_size)


@router.get("/{job_id}", response_model=JobStatusResponse)
async def get_job(job_id: str) -> JobStatusResponse:
    use_case = build_get_status_use_case()
    result = await use_case.execute(job_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"job {job_id} not found")
    return result


@router.post("/{job_id}/resume", response_model=JobStatusResponse)
async def resume_job(job_id: str) -> JobStatusResponse:
    use_case = build_resume_job_use_case()
    result = await use_case.execute(job_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"job {job_id} not found")
    return result


@router.get("/{job_id}/result", response_model=JobResultResponse)
async def get_job_result(job_id: str) -> JobResultResponse:
    use_case = build_get_result_use_case()
    result = await use_case.execute(job_id)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"no extraction result yet for job {job_id} (may still be processing or awaiting review)",
        )
    return result


