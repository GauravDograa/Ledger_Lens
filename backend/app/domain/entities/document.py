"""Document entity — raw PDF + classification metadata."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from ..enums import DocType


@dataclass
class Document:
    id: str
    object_key: str
    original_filename: str
    mime_type: str
    size_bytes: int
    sha256: str
    doc_type: Optional[DocType] = None
    classifier_confidence: Optional[float] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    metadata: dict = field(default_factory=dict)
