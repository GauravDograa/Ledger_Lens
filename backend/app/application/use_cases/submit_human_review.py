"""SubmitHumanReviewUseCase — apply corrections and resume the LangGraph run.

The graph is paused at interrupt_before=['human_review']. We:
  1) Update the state with the review decision
  2) Invoke the graph with the same thread_id to resume
"""

from __future__ import annotations

import logging
from typing import Any

from app.application.dtos.jobs import JobStatusResponse
from app.domain.enums import JobStatus
from app.application.use_cases.finalize_processing import persist_completed_job

logger = logging.getLogger(__name__)


class SubmitHumanReviewUseCase:
    def __init__(self, *, uow_factory: Any, settings: Any) -> None:
        self._uow_factory = uow_factory
        self._settings = settings

    async def execute(self, *, job_id: str, decision: str, notes: str | None, corrections: dict | None) -> JobStatusResponse:
        from app.di import get_graph_singleton  # local to avoid cycle

        graph = get_graph_singleton()
        config = {"configurable": {"thread_id": job_id}}

        # Apply the review decision into the persisted state
        async with self._uow_factory() as uow:
            job = await uow.jobs.get(job_id)
            if not job:
                raise LookupError("job not found")
            if job.status is not JobStatus.AWAITING_REVIEW:
                raise ValueError(f"job is not awaiting review (status={job.status.value})")
            # Persist the decision in the job metadata
            md = dict(job.metadata or {})
            md["human_review"] = {
                "decision": decision,
                "notes": notes,
                "corrections": corrections or {},
            }
            job.metadata = md
            job.status = JobStatus.RUNNING
            job.current_node = "json_formatter"
            await uow.jobs.update(job)
            await uow.audit.add(
                _audit("human_review.submitted", job_id=job_id, payload={"decision": decision})
            )

        # Resume the graph: update state then invoke(None)
        review_payload = {
            "decision": decision,
            "notes": notes or "",
            "corrections": corrections or {},
        }
        try:
            await graph.aupdate_state(config, {"human_review_decision": review_payload})
            final_state = await graph.ainvoke(None, config=config)
            completed = await persist_completed_job(
                uow_factory=self._uow_factory,
                job_id=job_id,
                final_state=final_state or {},
                finalized_by="human",
            )
            if not completed:
                raise RuntimeError("review resume finished without final_json")
        except Exception as e:
            logger.error("graph resume failed: %s", e)
            async with self._uow_factory() as uow:
                job = await uow.jobs.get(job_id)
                if job:
                    job.status = JobStatus.FAILED
                    job.error = f"resume failed: {e}"
                    await uow.jobs.update(job)
            raise

        # Return latest status (graph will have transitioned to COMPLETED)
        async with self._uow_factory() as uow:
            job = await uow.jobs.get(job_id)
            return JobStatusResponse(
                id=job.id,
                document_id=job.document_id,
                status=job.status,
                current_node=job.current_node,
                progress_pct=job.progress_pct,
                error=job.error,
                started_at=job.started_at,
                finished_at=job.finished_at,
                created_at=job.created_at,
                updated_at=job.updated_at,
                trace_id=job.trace_id,
                requires_human_review=False,
                observability=(job.metadata or {}).get("observability"),
            )


def _audit(event: str, *, job_id: str, payload: dict | None = None):
    from datetime import datetime, timezone

    from app.domain.entities.audit import AuditEvent

    return AuditEvent(
        actor="api",
        event=event,
        job_id=job_id,
        payload=payload or {},
        created_at=datetime.now(timezone.utc),
    )

