"""Common error envelope."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class ErrorBody(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    trace_id: Optional[str] = None


class ErrorEnvelope(BaseModel):
    error: ErrorBody
