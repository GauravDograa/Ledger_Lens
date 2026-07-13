"""POST /jobs/{id}/review — submit human-review corrections and resume the graph."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from app.application.dtos.jobs import JobStatusResponse
from app.application.dtos.review import ReviewSubmission
from app.di import build_submit_review_use_case

router = APIRouter(prefix="/jobs", tags=["review"])
logger = logging.getLogger(__name__)


@router.post("/{job_id}/review", response_model=JobStatusResponse)
async def submit_review(job_id: str, body: ReviewSubmission) -> JobStatusResponse:
    use_case = build_submit_review_use_case()
    try:
        return await use_case.execute(
            job_id=job_id,
            decision=body.decision,
            notes=body.notes,
            corrections=body.corrections,
        )
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
