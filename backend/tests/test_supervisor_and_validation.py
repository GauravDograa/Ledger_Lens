from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.agents import supervisor_agent, validation_agent
from app.agents.base import AgentContext


def _ctx() -> AgentContext:
    return AgentContext(
        job_id="job-1",
        document_id="doc-1",
        trace_id="trace-1",
        settings=SimpleNamespace(human_review_threshold=0.85, ollama_text_model="text-model"),
        llm=None,
        ocr=None,
        storage=None,
        progress=None,
        uow_factory=None,
    )


@pytest.mark.asyncio
async def test_supervisor_plans_gst_specialists_and_mcp_tools() -> None:
    result = await supervisor_agent.run(
        _ctx(),
        doc_type="gst_invoice",
        classifier_confidence=0.91,
        classifier_reason="GSTIN and tax totals present",
    )

    assert result.output["requires_review_hint"] is False
    assert "gst_invoice_extractor" in result.output["specialists"]
    assert result.output["validation_tools"] == [
        "required_fields",
        "gstin_lookup",
        "vendor_database",
        "erp_duplicate_check",
    ]


@pytest.mark.asyncio
async def test_supervisor_flags_unknown_low_confidence_documents() -> None:
    result = await supervisor_agent.run(
        _ctx(),
        doc_type="unknown",
        classifier_confidence=0.42,
    )

    assert result.output["requires_review_hint"] is True
    assert "generic_document_extractor" in result.output["specialists"]
    assert any("unsupported_or_unknown_doc_type" in r for r in result.output["review_reasons"])
    assert any("classifier_confidence=0.42" in r for r in result.output["review_reasons"])


@pytest.mark.asyncio
async def test_validation_agent_records_mcp_tool_results() -> None:
    ctx = _ctx()
    ctx.llm = SimpleNamespace(
        chat=lambda *args, **kwargs: pytest.fail("LLM commentary should not run when errors exist")
    )
    extraction = {
        "fields": {
            "invoice_number": "INV-100",
            "invoice_date": "2026-07-12",
            "seller_name": "Example Vendor",
            "seller_gstin": "INVALID",
            "grand_total": 100,
            "subtotal": 100,
        }
    }

    result = await validation_agent.run(ctx, extraction)

    assert result.raw is not None
    assert [r["source"] for r in result.raw["mcp_tools"]] == [
        "gstin_lookup",
        "vendor_database",
        "erp_duplicate_check",
    ]
    assert any(f.rule_id == "gstin_format_invalid" for f in result.output)
    assert any(f.rule_id == "mcp_gstin_lookup_failed" for f in result.output)
