"""Human review submission DTO."""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class ReviewSubmission(BaseModel):
    decision: Literal["approve", "reject", "corrections"]
    notes: Optional[str] = None
    corrections: dict[str, Any] = Field(default_factory=dict)

