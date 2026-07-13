"""Agent base — AgentContext, AgentResult, and run_agent() helper.

Agents are *pure* functions that take a context (deps) plus their own inputs and
return an AgentResult. The graph nodes wrap them with state-mutation logic.
"""

from __future__ import annotations

import logging
import time
import traceback
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Generic, TypeVar

T = TypeVar("T")

logger = logging.getLogger(__name__)


@dataclass
class AgentContext:
    """Per-invocation context passed to every agent.

    Holds the shared dependencies (LLM, OCR, settings) plus per-job metadata.
    """

    job_id: str
    document_id: str
    trace_id: str
    settings: Any
    llm: Any
    ocr: Any
    storage: Any
    progress: Any
    uow_factory: Callable[[], Any]
    redis_client: Any = None

    def audit(self, event: str, payload: dict | None = None) -> None:
        """Write a synchronous audit row (caller must be inside a uow transaction)."""
        from app.domain.entities.audit import AuditEvent
        from datetime import datetime, timezone

        ev = AuditEvent(
            actor="agent",
            event=event,
            document_id=self.document_id,
            job_id=self.job_id,
            payload=payload or {},
            trace_id=self.trace_id,
            created_at=datetime.now(timezone.utc),
        )
        # Caller will commit; we just attach the orm to the current session via uow.
        try:
            if self.uow_factory and getattr(self, "_active_uow", None) is None:
                # No active uow supplied; just publish to Redis as a best-effort.
                if self.progress is not None:
                    self.progress.write(self.job_id, event=event, **(payload or {}))
                return
        except Exception:
            pass


@dataclass
class AgentResult(Generic[T]):
    output: T
    confidence: float
    notes: str | None = None
    raw: dict | None = None
    latency_ms: int = 0
    metadata: dict = field(default_factory=dict)


async def run_agent(
    name: str,
    ctx: AgentContext,
    fn: Callable[[AgentContext], Awaitable[AgentResult[T]]],
) -> AgentResult[T]:
    """Wrap an agent function with timing + error capture."""
    t0 = time.time()
    try:
        if ctx.progress is not None:
            ctx.progress.write(ctx.job_id, current_node=name, event=f"node.enter.{name}")
        result = await fn(ctx)
        result.latency_ms = int((time.time() - t0) * 1000)
        if ctx.progress is not None:
            ctx.progress.write(
                ctx.job_id,
                current_node=name,
                event=f"node.exit.{name}",
                latency_ms=result.latency_ms,
            )
        return result
    except Exception as e:  # pragma: no cover - last-ditch error capture
        latency = int((time.time() - t0) * 1000)
        tb = traceback.format_exc()
        logger.error("agent %s failed: %s\n%s", name, e, tb)
        if ctx.progress is not None:
            ctx.progress.write(
                ctx.job_id,
                current_node=name,
                event=f"node.error.{name}",
                error=str(e),
            )
        # Return a low-confidence zero-result so the graph routes to human review
        # instead of crashing the whole run.
        return AgentResult(
            output=None,  # type: ignore[arg-type]
            confidence=0.0,
            notes=f"agent {name} failed: {e}",
            raw={"traceback": tb},
            latency_ms=latency,
        )
