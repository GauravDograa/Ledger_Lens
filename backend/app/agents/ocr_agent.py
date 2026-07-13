"""OCR agent — wraps the OCRPipeline port into a typed agent result."""

from __future__ import annotations

import logging

from app.agents.base import AgentContext, AgentResult
from app.application.ports.ocr import OCRPage

logger = logging.getLogger(__name__)


async def run(ctx: AgentContext, pdf_path: str) -> AgentResult[list[OCRPage]]:
    pages: list[OCRPage] = ctx.ocr.run(pdf_path)
    if not pages:
        return AgentResult(
            output=[],
            confidence=0.0,
            notes="ocr produced no pages (likely unreadable pdf)",
        )
    avg = sum(p.confidence for p in pages) / max(1, len(pages))
    return AgentResult(
        output=pages,
        confidence=avg,
        notes=f"{len(pages)} pages, avg confidence {avg:.2f}",
        raw={"page_count": len(pages)},
    )
