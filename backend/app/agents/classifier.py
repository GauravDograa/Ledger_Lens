"""Classifier agent — qwen2.5-vl:7b vision -> DocType + confidence.

Input: first-page image (base64 PNG) + OCR text (low-cost hint).
Output: { doc_type: DocType, reason: str, confidence: float }
"""

from __future__ import annotations

import base64
import json
import logging
from pathlib import Path
from typing import Any

from app.agents.base import AgentContext, AgentResult
from app.application.ports.llm import LLMMessage, LLMRole
from app.domain.enums import DocType

logger = logging.getLogger(__name__)


CLASSIFIER_PROMPT = """You are an expert document classifier for an enterprise document processing system.
Look at the document image and identify its type. Respond ONLY with a JSON object:

{{"doc_type": "<one of: {doc_types}>", "reason": "<short justification>"}}

Rules:
- `gst_invoice` and `tax_invoice` follow the Indian GST/tax format with seller/buyer GSTINs, tax line items and a tax-inclusive total.
- `purchase_order` is a buy-side order, not a tax invoice.
- `challan` and `receipt` are short single-page documents.
- `bank_statement` has rows of transactions and an account summary.
- `insurance_doc` is an insurance policy or claim.
- `medical_bill` has ICD/CPT codes or itemised hospital charges.
- If unsure, use `unknown`.

Do not include any prose outside the JSON."""


def _render_prompt(doc_types: list[str]) -> str:
    return CLASSIFIER_PROMPT.format(doc_types=", ".join(doc_types))


def _png_b64_from_path(path: str) -> str:
    return base64.b64encode(Path(path).read_bytes()).decode("ascii")


def _png_b64_from_pdf_first_page(pdf_path: str) -> str | None:
    try:
        from pdf2image import convert_from_path  # local import — heavy

        images = convert_from_path(pdf_path, dpi=200, first_page=1, last_page=1, fmt="png")
        if not images:
            return None
        from io import BytesIO

        buf = BytesIO()
        images[0].save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception as e:
        logger.warning("could not render first page: %s", e)
        return None


async def run(ctx: AgentContext, pdf_path: str, ocr_pages: list | None = None) -> AgentResult[dict]:
    settings = ctx.settings
    img_b64 = _png_b64_from_pdf_first_page(pdf_path)
    if img_b64 is None:
        return AgentResult(
            output={"doc_type": DocType.UNKNOWN.value, "reason": "no image available"},
            confidence=0.0,
            notes="classifier could not render first page",
        )

    doc_types = [d.value for d in DocType]
    sys_msg = LLMMessage(role=LLMRole.SYSTEM, content=_render_prompt(doc_types))
    user_content = "Classify this document."
    if ocr_pages:
        # Tiny hint: first 600 chars of OCR text
        try:
            sample = " ".join(b.text for p in ocr_pages for b in p.blocks)[:600]
        except Exception:
            sample = ""
        if sample.strip():
            user_content += f"\n\nOCR snippet (first 600 chars):\n{sample}"
    user_msg = LLMMessage(role=LLMRole.USER, content=user_content, images_b64=[img_b64])

    resp = await ctx.llm.chat(
        [sys_msg, user_msg],
        model=settings.ollama_vision_model,
        temperature=0.0,
        json_mode=True,
    )
    parsed: Any = None
    if resp.parsed:
        parsed = resp.parsed
    else:
        try:
            parsed = json.loads(resp.text)
        except Exception:
            parsed = {"doc_type": "unknown", "reason": "classifier returned non-JSON"}

    raw_doc_type = (parsed.get("doc_type") or "unknown").strip().lower()
    try:
        doc_type = DocType(raw_doc_type)
    except ValueError:
        doc_type = DocType.UNKNOWN

    # Hybrid confidence: LLM self-rating extracted from `reason` (none here, default
    # 0.7) capped to 0.5 floor when the model's first pick is `unknown`.
    self_rated = 0.7
    if doc_type is DocType.UNKNOWN:
        confidence = 0.5
    else:
        # Heuristic: if the JSON had a clear doc_type field, bump confidence.
        confidence = max(0.6, min(0.99, self_rated + 0.15))

    return AgentResult(
        output={"doc_type": doc_type.value, "reason": parsed.get("reason", "")},
        confidence=confidence,
        notes=f"vision model {settings.ollama_vision_model}",
        raw={"llm": resp.raw, "self_rated": self_rated},
    )
