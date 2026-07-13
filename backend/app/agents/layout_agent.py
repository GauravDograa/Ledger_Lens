"""Layout agent — vision LLM identifies semantic sections (header, table, totals, footer).

Returns: { sections: [{name, bbox, page_no, content_hint}], confidence }
"""

from __future__ import annotations

import base64
import json
import logging
from io import BytesIO

from PIL import Image

from app.agents.base import AgentContext, AgentResult
from app.application.ports.llm import LLMMessage, LLMRole

logger = logging.getLogger(__name__)


LAYOUT_PROMPT = """You are a layout-aware vision assistant.
Look at the document page and identify the major sections present. Respond ONLY with JSON:

{
  "sections": [
    {"name": "header" | "seller" | "buyer" | "line_items" | "totals" | "tax" | "footer" | "other",
     "page_no": 1,
     "content_hint": "<1 sentence describing what's there>"}
  ]
}

The document type is: {doc_type}.
Only return sections that are actually visible."""


async def run(
    ctx: AgentContext,
    pdf_path: str,
    doc_type: str,
    ocr_pages: list,
) -> AgentResult[dict]:
    settings = ctx.settings
    try:
        from pdf2image import convert_from_path

        images: list[Image.Image] = convert_from_path(pdf_path, dpi=180, fmt="png")
    except Exception as e:
        logger.warning("layout render failed: %s", e)
        return AgentResult(
            output={"sections": [], "missing": ["render_failed"]},
            confidence=0.0,
            notes=f"render failed: {e}",
        )

    if not images:
        return AgentResult(output={"sections": []}, confidence=0.0, notes="no pages")

    images_b64: list[str] = []
    for img in images:
        buf = BytesIO()
        img.save(buf, format="PNG")
        images_b64.append(base64.b64encode(buf.getvalue()).decode("ascii"))

    sys_msg = LLMMessage(role=LLMRole.SYSTEM, content=LAYOUT_PROMPT.format(doc_type=doc_type))
    user_msg = LLMMessage(
        role=LLMRole.USER,
        content=f"Identify the sections of this {doc_type}. Return JSON only.",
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
                parsed = {"sections": []}
    except Exception as e:
        logger.warning("layout llm failed: %s", e)
        parsed = {"sections": []}

    sections = parsed.get("sections") or []
    # Structural cap: confidence 0.6 if required sections missing for a GST invoice.
    required = {"header", "line_items", "totals"}
    present = {s.get("name") for s in sections}
    missing = required - present
    if doc_type in ("gst_invoice", "tax_invoice") and missing:
        structural = 0.6
    else:
        structural = 0.95

    self_rated = float(parsed.get("confidence", 0.8) or 0.8)
    confidence = min(self_rated, structural)

    return AgentResult(
        output={"sections": sections, "missing": sorted(missing)},
        confidence=confidence,
        notes=f"{len(sections)} sections identified, missing={sorted(missing)}",
        raw={"llm": getattr(resp, "raw", {})},
    )
