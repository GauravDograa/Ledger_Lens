"""Extraction agent — vision LLM fills the GSTInvoiceExtraction schema.

Hybrid confidence: structural (0.10 per missing required field) ⊓ self-rated.
"""

from __future__ import annotations

import base64
import json
import logging
from io import BytesIO
from typing import Any

from PIL import Image

from app.agents.base import AgentContext, AgentResult
from app.application.ports.llm import LLMMessage, LLMRole
from app.domain.entities.extraction import GSTInvoiceExtraction

logger = logging.getLogger(__name__)


GST_INVOICE_SCHEMA_DESCRIPTION = """
{
  "invoice_number": string | null,
  "invoice_date": "YYYY-MM-DD" | null,
  "seller_name": string | null,
  "seller_gstin": string | null,
  "seller_address": string | null,
  "buyer_name": string | null,
  "buyer_gstin": string | null,
  "buyer_address": string | null,
  "place_of_supply": string | null,
  "line_items": [
    {
      "sl_no": int | null,
      "description": string,
      "hsn_sac": string | null,
      "quantity": number | null,
      "unit_price": number | null,
      "discount": number | null,
      "taxable_value": number | null,
      "cgst_rate": number | null,
      "cgst_amount": number | null,
      "sgst_rate": number | null,
      "sgst_amount": number | null,
      "igst_rate": number | null,
      "igst_amount": number | null,
      "total": number | null
    }
  ],
  "subtotal": number | null,
  "total_discount": number | null,
  "total_tax": number | null,
  "cgst_total": number | null,
  "sgst_total": number | null,
  "igst_total": number | null,
  "round_off": number | null,
  "grand_total": number | null,
  "amount_in_words": string | null,
  "currency": "INR" | null,
  "irn": string | null,
  "ack_number": string | null,
  "ack_date": "YYYY-MM-DD" | null
}
"""

EXTRACTION_PROMPT = """You are an expert invoice-extraction agent for an enterprise system.
Look at the document image and return a JSON object that strictly conforms to the schema below.
If a field is not visible, use null. Do NOT include any prose outside the JSON. Do NOT add fields not in the schema.

Schema:
{schema}
"""


def _missing_required_penalty(payload: dict[str, Any]) -> int:
    """Return a penalty 0..1 derived from missing required fields."""
    required = ["invoice_number", "invoice_date", "seller_name", "seller_gstin", "grand_total"]
    missing = sum(1 for r in required if payload.get(r) in (None, "", []))
    return min(1.0, 0.10 * missing)


async def _render_pages_b64(pdf_path: str, max_pages: int = 2) -> tuple[list[str], list[Image.Image]]:
    from pdf2image import convert_from_path

    images = convert_from_path(pdf_path, dpi=200, fmt="png", first_page=1, last_page=max_pages)
    b64: list[str] = []
    for img in images:
        buf = BytesIO()
        img.save(buf, format="PNG")
        b64.append(base64.b64encode(buf.getvalue()).decode("ascii"))
    return b64, images


async def run(
    ctx: AgentContext,
    pdf_path: str,
    doc_type: str,
    ocr_pages: list | None = None,
) -> AgentResult[dict]:
    settings = ctx.settings
    if doc_type not in ("gst_invoice", "tax_invoice"):
        return AgentResult(
            output={"doc_type": doc_type, "fields": {}, "schema_version": f"{doc_type}_v1"},
            confidence=0.4,
            notes=f"extraction not implemented for {doc_type} in Phase 1",
        )

    try:
        images_b64, _ = await _render_pages_b64(pdf_path, max_pages=2)
    except Exception as e:
        logger.error("render failed in extraction: %s", e)
        return AgentResult(output={"doc_type": doc_type, "fields": {}}, confidence=0.0, notes=f"render failed: {e}")

    sys_msg = LLMMessage(
        role=LLMRole.SYSTEM, content=EXTRACTION_PROMPT.format(schema=GST_INVOICE_SCHEMA_DESCRIPTION)
    )
    user_msg = LLMMessage(
        role=LLMRole.USER,
        content="Extract the GST invoice fields from the images. Return strict JSON only.",
        images_b64=images_b64,
    )

    try:
        resp = await ctx.llm.chat(
            [sys_msg, user_msg],
            model=settings.ollama_vision_model,
            temperature=0.0,
            json_mode=True,
        )
        parsed = resp.parsed
        if parsed is None:
            try:
                parsed = json.loads(resp.text)
            except Exception:
                parsed = {}
    except Exception as e:
        logger.error("extraction llm failed: %s", e)
        return AgentResult(output={"doc_type": doc_type, "fields": {}}, confidence=0.0, notes=f"llm failed: {e}")

    # Validate via Pydantic (drops unknown fields, normalises types).
    try:
        obj = GSTInvoiceExtraction.model_validate(parsed)
        fields = obj.model_dump(exclude_none=True, mode="json")
    except Exception as e:
        logger.warning("pydantic validate failed; returning raw: %s", e)
        fields = parsed or {}

    structural = 1.0 - _missing_required_penalty(fields)
    self_rated = 0.85
    confidence = min(self_rated, structural)
    # Ensure line items is a list even if absent
    if "line_items" not in fields:
        fields["line_items"] = []

    return AgentResult(
        output={"doc_type": doc_type, "schema_version": "gst_invoice_v1", "fields": fields},
        confidence=confidence,
        notes=f"structural={structural:.2f} self_rated={self_rated:.2f}",
        raw={"llm": getattr(resp, "raw", {})},
    )
