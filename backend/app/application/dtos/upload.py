"""Upload response DTO."""

from __future__ import annotations

from pydantic import BaseModel


class UploadResponse(BaseModel):
    document_id: str
    job_id: str
    status_url: str
