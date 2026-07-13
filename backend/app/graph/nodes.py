"""Thin LangGraph nodes wrapping agent functions.

Each node:
  1. Reads from the shared state
  2. Calls the corresponding agent
  3. Mutates the state with the agent result
  4. Records a step in `state['steps']` for audit
"""

from __future__ import annotations

import logging
import time
from typing import Any

from app.agents import (
    classifier,
    extraction_agent,
    json_formatter_agent,
    layout_agent,
    ocr_agent,
    supervisor_agent,
    validation_agent,
)
from app.agents.base import AgentContext, AgentResult, run_agent
from app.domain.enums import Severity

logger = logging.getLogger(__name__)


def _serialize_pages(pages: list[Any]) -> list[dict]:
    out: list[dict] = []
    for p in pages:
        try:
            out.append(
                {
                    "page_no": p.page_no,
                    "width": p.width,
                    "height": p.height,
                    "confidence": p.confidence,
                    "blocks": [
                        {
                            "text": b.text,
                            "bbox": list(b.bbox),
                            "confidence": b.confidence,
                            "order": b.order,
                            "block_type": b.block_type,
                            "region_name": b.region_name,
                        }
                        for b in p.blocks
                    ],
                    "regions": [
                        {
                            "name": r.name,
                            "bbox": list(r.bbox),
                            "confidence": r.confidence,
                        }
                        for r in p.regions
                    ],
                }
            )
        except Exception:
            continue
    return out


def _step(name: str, **fields: Any) -> dict:
    return {"node": name, "ts": int(time.time() * 1000), **fields}


async def _build_ctx(state: dict[str, Any]) -> AgentContext:
    # Each node gets a fresh context whose storage/uow/etc come from di.
    from app.di import build_agent_context

    return build_agent_context(
        job_id=state["job_id"],
        document_id=state["document_id"],
        trace_id=state.get("trace_id") or "",
    )


# ---------------------------------------------------------------- classifier --

async def classifier_node(state: dict[str, Any]) -> dict[str, Any]:
    ctx = await _build_ctx(state)
    ocr_pages = state.get("pages")
    pdf_path = state.get("pdf_path", "")

    async def _go(c: AgentContext) -> AgentResult[dict]:
        return await classifier.run(c, pdf_path=pdf_path, ocr_pages=ocr_pages)

    result = await run_agent("classifier", ctx, _go)
    out = (result.output or {}) if result else {}
    doc_type = out.get("doc_type") or "unknown"
    return {
        "doc_type": doc_type,
        "classifier_confidence": float(result.confidence or 0.0),
        "classifier_reason": out.get("reason", ""),
        "steps": [_step("classifier", confidence=result.confidence, latency_ms=result.latency_ms, doc_type=doc_type)],
    }



# ---------------------------------------------------------------- supervisor --

async def supervisor_node(state: dict[str, Any]) -> dict[str, Any]:
    ctx = await _build_ctx(state)
    doc_type = state.get("doc_type", "unknown")
    classifier_confidence = float(state.get("classifier_confidence") or 0.0)
    classifier_reason = state.get("classifier_reason")

    async def _go(c: AgentContext) -> AgentResult[dict]:
        return await supervisor_agent.run(
            c,
            doc_type=doc_type,
            classifier_confidence=classifier_confidence,
            classifier_reason=classifier_reason,
        )

    result = await run_agent("supervisor", ctx, _go)
    plan = result.output or {}
    return {
        "supervisor_plan": plan,
        "supervisor_confidence": float(result.confidence or 0.0),
        "steps": [
            _step(
                "supervisor",
                confidence=result.confidence,
                specialists=plan.get("specialists", []),
                validation_tools=plan.get("validation_tools", []),
                latency_ms=result.latency_ms,
            )
        ],
    }

# ---------------------------------------------------------------- OCR --

async def ocr_node(state: dict[str, Any]) -> dict[str, Any]:
    ctx = await _build_ctx(state)
    pdf_path = state.get("pdf_path", "")

    async def _go(c: AgentContext) -> AgentResult[list]:
        return await ocr_agent.run(c, pdf_path=pdf_path)

    result = await run_agent("ocr", ctx, _go)
    pages = result.output or []
    return {
        "pages": _serialize_pages(pages),
        "ocr_confidence": float(result.confidence or 0.0),
        "steps": [_step("ocr", confidence=result.confidence, pages=len(pages), latency_ms=result.latency_ms)],
    }


# ---------------------------------------------------------------- layout --

async def layout_node(state: dict[str, Any]) -> dict[str, Any]:
    ctx = await _build_ctx(state)
    pdf_path = state.get("pdf_path", "")
    doc_type = state.get("doc_type", "unknown")
    ocr_pages = state.get("pages") or []

    async def _go(c: AgentContext) -> AgentResult[dict]:
        return await layout_agent.run(c, pdf_path=pdf_path, doc_type=doc_type, ocr_pages=ocr_pages)

    result = await run_agent("layout", ctx, _go)
    out = result.output or {}
    return {
        "layout_sections": out.get("sections", []),
        "layout_confidence": float(result.confidence or 0.0),
        "steps": [_step("layout", confidence=result.confidence, sections=len(out.get("sections", [])), latency_ms=result.latency_ms)],
    }


# ---------------------------------------------------------------- extraction --

async def extraction_node(state: dict[str, Any]) -> dict[str, Any]:
    ctx = await _build_ctx(state)
    pdf_path = state.get("pdf_path", "")
    doc_type = state.get("doc_type", "unknown")

    async def _go(c: AgentContext) -> AgentResult[dict]:
        return await extraction_agent.run(c, pdf_path=pdf_path, doc_type=doc_type, ocr_pages=state.get("pages"))

    result = await run_agent("extraction", ctx, _go)
    out = result.output or {"doc_type": doc_type, "fields": {}}
    return {
        "extraction": out,
        "extraction_confidence": float(result.confidence or 0.0),
        "extraction_raw": getattr(result, "raw", None),
        "steps": [_step("extraction", confidence=result.confidence, doc_type=doc_type, latency_ms=result.latency_ms)],
    }


# ---------------------------------------------------------------- validation --

async def validation_node(state: dict[str, Any]) -> dict[str, Any]:
    ctx = await _build_ctx(state)
    extraction = state.get("extraction") or {}

    async def _go(c: AgentContext) -> AgentResult[list]:
        return await validation_agent.run(c, extraction=extraction)

    result = await run_agent("validation", ctx, _go)
    findings = result.output or []
    finding_dicts = [
        {
            "rule_id": f.rule_id,
            "severity": f.severity.value,
            "message": f.message,
            "field": f.field,
            "expected": f.expected,
            "actual": f.actual,
        }
        for f in findings
    ]
    # Overall confidence: hybrid of (extraction, ocr, layout, validation) with validation carrying most weight.
    parts = [
        float(state.get("extraction_confidence") or 0.0),
        float(state.get("ocr_confidence") or 0.0),
        float(state.get("layout_confidence") or 0.0),
        float(result.confidence or 0.0),
    ]
    weights = [0.45, 0.20, 0.15, 0.20]
    overall = sum(p * w for p, w in zip(parts, weights)) if all(parts) else 0.0
    return {
        "findings": finding_dicts,
        "validation_confidence": float(result.confidence or 0.0),
        "validation_tool_results": (result.raw or {}).get("mcp_tools", []),
        "overall_confidence": overall,
        "steps": [_step("validation", confidence=result.confidence, findings=len(finding_dicts), overall=overall, latency_ms=result.latency_ms)],
    }


# ---------------------------------------------------------------- json_formatter --

async def json_formatter_node(state: dict[str, Any]) -> dict[str, Any]:
    ctx = await _build_ctx(state)
    extraction = state.get("extraction") or {}
    findings = state.get("findings") or []
    decision = state.get("human_review_decision") or {}
    corrections = decision.get("corrections") if isinstance(decision, dict) else None

    async def _go(c: AgentContext) -> AgentResult[dict]:
        return await json_formatter_agent.run(c, extraction=extraction, findings=findings, human_corrections=corrections)

    result = await run_agent("json_formatter", ctx, _go)
    final = result.output or {}
    return {
        "final_json": final,
        "auto_approved": True if not corrections else False,
        "steps": [_step("json_formatter", confidence=result.confidence, latency_ms=result.latency_ms)],
    }


# ---------------------------------------------------------------- human_review --

async def human_review_node(state: dict[str, Any]) -> dict[str, Any]:
    """No-op stub. The graph is paused via interrupt_before; this only runs if
    the interrupt is bypassed (e.g. by directly invoking this node in a test)."""
    from app.agents import human_review_agent
    from app.agents.base import AgentContext

    ctx = await _build_ctx(state)
    async def _go(c: AgentContext):
        return await human_review_agent.run(c, state=state)
    result = await run_agent("human_review", ctx, _go)
    decision = state.get("human_review_decision") or {}
    reason: list[str] = []
    if float(state.get("overall_confidence") or 0.0) < 0.85:
        reason.append(f"overall_confidence={state.get('overall_confidence'):.2f} < 0.85")
    if any((f or {}).get("severity") == "error" for f in state.get("findings", [])):
        reason.append("validation has errors")
    return {
        "requires_human_review": True,
        "human_review_reason": reason or ["routed_by_validation"],
        "human_review_payload": (result.output or {}).get("payload", {}),
        "steps": [_step("human_review", latency_ms=result.latency_ms)],
    }


