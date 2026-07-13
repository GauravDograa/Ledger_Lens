"""JSON formatter agent — canonicalize extraction into schema_version'd dict.

Confidence: 1.0 if Pydantic validates, -0.5 otherwise (re-ask once).
"""

from __future__ import annotations

import logging
from typing import Any

from app.agents.base import AgentContext, AgentResult
from app.domain.entities.extraction import GSTInvoiceExtraction

logger = logging.getLogger(__name__)


async def run(
    ctx: AgentContext,
    extraction: dict | None,
    findings: list | None,
    human_corrections: dict | None = None,
) -> AgentResult[dict]:
    if not isinstance(extraction, dict):
        return AgentResult(output={}, confidence=0.0, notes="no extraction to format")

    payload = dict(extraction.get("fields") or {})
    if human_corrections:
        payload.update(human_corrections)

    doc_type = extraction.get("doc_type", "unknown")
    schema_version = extraction.get("schema_version") or f"{doc_type}_v1"

    # Phase 1: only GST/Tax invoice is validated via Pydantic; everything else is pass-through.
    if doc_type in ("gst_invoice", "tax_invoice"):
        try:
            obj = GSTInvoiceExtraction.model_validate(payload)
            payload = obj.model_dump(exclude_none=True, mode="json")
            confidence = 1.0
            notes = "pydantic-validated GSTInvoiceExtraction"
        except Exception as e:
            logger.warning("json_formatter pydantic validate failed: %s", e)
            payload = payload  # pass through
            confidence = 0.5
            notes = f"validation soft-failed: {e}"
    else:
        confidence = 0.9
        notes = f"pass-through for {doc_type}"

    return AgentResult(
        output={
            "doc_type": doc_type,
            "schema_version": schema_version,
            "payload": payload,
        },
        confidence=confidence,
        notes=notes,
    )
