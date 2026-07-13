"""POST /documents — upload a PDF and enqueue processing."""

from __future__ import annotations

import logging

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.application.dtos.upload import UploadResponse
from app.di import build_upload_use_case

router = APIRouter(prefix="/documents", tags=["documents"])
logger = logging.getLogger(__name__)


@router.post("", response_model=UploadResponse, status_code=202)
async def upload_document(file: UploadFile = File(...)) -> UploadResponse:
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="empty file")
    use_case = build_upload_use_case()
    result = await use_case.execute(
        filename=file.filename or "untitled.pdf",
        mime_type=file.content_type or "application/pdf",
        data=data,
    )
    return UploadResponse(
        document_id=result.document_id,
        job_id=result.job_id,
        status_url=result.status_url,
    )
