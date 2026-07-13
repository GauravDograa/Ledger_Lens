"""DocumentProcessingState — the spine of the LangGraph state machine.

Sections:
- Identity (doc/job ids, paths)
- Classification
- OCR
- Layout
- Extraction
- Validation
- Final
- Human review
- Telemetry
"""

from __future__ import annotations

from typing import Annotated, Any, Optional, TypedDict

from operator import add as list_add

from app.domain.entities.extraction import ExtractionFields  # type alias


def _steps_reducer(a: list[dict], b: list[dict]) -> list[dict]:
    return (a or []) + (b or [])


def _errors_reducer(a: list[dict], b: list[dict]) -> list[dict]:
    return (a or []) + (b or [])


def _findings_reducer(a: list[dict], b: list[dict]) -> list[dict]:
    return (a or []) + (b or [])


class DocumentProcessingState(TypedDict, total=False):
    # ---------- identity ----------
    document_id: str
    job_id: str
    object_key: str
    pdf_path: str
    mime_type: str

    # ---------- classification ----------
    doc_type: Optional[str]
    classifier_confidence: Optional[float]
    classifier_reason: Optional[str]
    supervisor_plan: Optional[dict]
    supervisor_confidence: Optional[float]

    # ---------- OCR ----------
    pages: list[dict]  # OCRPage serialized
    ocr_confidence: Optional[float]

    # ---------- Layout ----------
    layout_sections: list[dict]
    layout_confidence: Optional[float]

    # ---------- Extraction ----------
    extraction: Optional[dict]  # {doc_type, schema_version, fields}
    extraction_confidence: Optional[float]
    extraction_raw: Optional[dict]

    # ---------- Validation ----------
    findings: Annotated[list[dict], _findings_reducer]
    validation_confidence: Optional[float]
    validation_tool_results: list[dict]

    # ---------- Final ----------
    final_json: Optional[dict]
    overall_confidence: Optional[float]
    auto_approved: Optional[bool]

    # ---------- Human review ----------
    requires_human_review: Optional[bool]
    human_review_reason: Optional[list[str]]
    human_review_payload: Optional[dict]
    human_review_decision: Optional[dict]  # {decision, notes, corrections}

    # ---------- Telemetry ----------
    steps: Annotated[list[dict], _steps_reducer]
    errors: Annotated[list[dict], _errors_reducer]
    trace_id: Optional[str]


