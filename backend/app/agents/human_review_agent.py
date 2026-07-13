"""Human review agent — placeholder; the graph is paused via interrupt_before.

When the user POSTs /jobs/{id}/review, the use-case calls graph.update_state with
{human_review_decision: corrections, auto_approve: bool} and then graph.invoke(None)
to resume past the interrupt.
"""

from __future__ import annotations

import logging
from typing import Any

from app.agents.base import AgentContext, AgentResult
from app.domain.enums import DocType

logger = logging.getLogger(__name__)


def build_payload(state: dict[str, Any]) -> dict[str, Any]:
    """The payload sent to the human reviewer (also written to audit log)."""
    return {
        "doc_type": state.get("doc_type"),
        "overall_confidence": state.get("overall_confidence"),
        "extraction_preview": (state.get("extraction") or {}).get("fields", {}),
        "findings": [
            {
                "rule_id": f.get("rule_id"),
                "severity": f.get("severity"),
                "message": f.get("message"),
                "field": f.get("field"),
            }
            for f in state.get("findings", [])
        ],
        "reasons": state.get("human_review_reason") or [],
    }


async def run(ctx: AgentContext, state: dict[str, Any]) -> AgentResult[dict]:
    """The node is a no-op; the graph is paused at interrupt_before. This function
    is only called if interrupt is somehow bypassed (it isn't in normal flow)."""
    payload = build_payload(state)
    logger.info("human_review node reached (should be paused): job=%s", ctx.job_id)
    return AgentResult(
        output={"payload": payload, "status": "paused"},
        confidence=1.0,
        notes="graph paused via interrupt_before; awaiting POST /jobs/{id}/review",
    )
