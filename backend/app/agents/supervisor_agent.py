"""Supervisor agent - plans specialist execution for the document run.

The graph still executes a deterministic backbone, but this agent records the
runtime routing decision that a production supervisor would use to fan out
specialists by document type, confidence, and review risk.
"""

from __future__ import annotations

from typing import Any

from app.agents.base import AgentContext, AgentResult


async def run(
    ctx: AgentContext,
    *,
    doc_type: str,
    classifier_confidence: float,
    classifier_reason: str | None = None,
) -> AgentResult[dict[str, Any]]:
    specialists = ["ocr", "layout"]
    validation_tools = ["required_fields"]
    review_reasons: list[str] = []

    if doc_type in ("gst_invoice", "tax_invoice"):
        specialists.extend(["gst_invoice_extractor", "gst_tax_validator"])
        validation_tools.extend(["gstin_lookup", "vendor_database", "erp_duplicate_check"])
    elif doc_type == "purchase_order":
        specialists.extend(["purchase_order_extractor", "vendor_database"])
        validation_tools.extend(["vendor_database", "erp_duplicate_check"])
    else:
        specialists.append("generic_document_extractor")
        review_reasons.append(f"unsupported_or_unknown_doc_type={doc_type}")

    if classifier_confidence < ctx.settings.human_review_threshold:
        review_reasons.append(f"classifier_confidence={classifier_confidence:.2f}")

    plan = {
        "doc_type": doc_type,
        "specialists": specialists,
        "validation_tools": validation_tools,
        "requires_review_hint": bool(review_reasons),
        "review_reasons": review_reasons,
        "classifier_reason": classifier_reason or "",
    }
    confidence = min(0.99, max(0.5, classifier_confidence))
    return AgentResult(output=plan, confidence=confidence, notes="supervisor routing plan")
