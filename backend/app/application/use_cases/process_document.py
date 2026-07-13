"""ProcessDocumentUseCase — drives a job through the LangGraph runnable.

Invoked by the RQ worker (`process_document_job`).
"""

from __future__ import annotations

import logging
import os
import tempfile
import uuid
from datetime import datetime, timezone
from typing import Any

from app.application.use_cases.finalize_processing import build_observability, persist_completed_job

logger = logging.getLogger(__name__)


class ProcessDocumentUseCase:
    def __init__(
        self,
        *,
        storage: Any,
        uow_factory: Any,
        progress: Any,
        settings: Any,
        graph: Any,
    ) -> None:
        self._storage = storage
        self._uow_factory = uow_factory
        self._progress = progress
        self._settings = settings
        self._graph = graph

    async def execute(self, job_id: str) -> dict:
        trace_id = str(uuid.uuid4())
        started = datetime.now(timezone.utc)

        async with self._uow_factory() as uow:
            job = await uow.jobs.get(job_id)
            if not job:
                raise LookupError(f"job {job_id} not found")
            doc = await uow.documents.get(job.document_id)
            if not doc:
                raise LookupError(f"document {job.document_id} not found")

            job.status = _status("running")
            job.started_at = started
            job.current_node = "classifier"
            job.trace_id = trace_id
            job.progress_pct = 5
            await uow.jobs.update(job)
            await uow.audit.add(_audit("job.started", job_id=job_id, doc_id=doc.id, payload={"trace_id": trace_id}))

        # Download PDF to /tmp
        tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        tmp_path = tmp.name
        tmp.close()
        try:
            pdf_bytes = self._storage.get_bytes(doc.object_key)
            with open(tmp_path, "wb") as fh:
                fh.write(pdf_bytes)
        except Exception as e:
            logger.error("download failed: %s", e)
            async with self._uow_factory() as uow:
                job = await uow.jobs.get(job_id)
                if job:
                    job.status = _status("failed")
                    job.error = f"download failed: {e}"
                    job.finished_at = datetime.now(timezone.utc)
                    await uow.jobs.update(job)
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise

        initial_state: dict[str, Any] = {
            "document_id": doc.id,
            "job_id": job_id,
            "object_key": doc.object_key,
            "pdf_path": tmp_path,
            "mime_type": doc.mime_type,
            "trace_id": trace_id,
            "steps": [],
            "errors": [],
            "findings": [],
        }
        config = {"configurable": {"thread_id": job_id}}

        final_state: dict[str, Any] = {}
        try:
            self._progress.write(job_id, current_node="graph", event="graph.start")
            # The graph is async. .ainvoke will return once it pauses (interrupt_before) or finishes.
            final_state = await self._graph.ainvoke(initial_state, config=config)
        except Exception as e:
            logger.exception("graph ainvoke failed: %s", e)
            async with self._uow_factory() as uow:
                job = await uow.jobs.get(job_id)
                if job:
                    job.status = _status("failed")
                    job.error = f"graph failed: {e}"
                    job.finished_at = datetime.now(timezone.utc)
                    await uow.jobs.update(job)
                    await uow.audit.add(_audit("job.failed", job_id=job_id, doc_id=doc.id, payload={"error": str(e)}))
            raise
        finally:
            try:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
            except Exception:
                pass

        if _paused_for_human_review(self._graph, config, final_state):
            await _mark_awaiting_review(
                uow_factory=self._uow_factory,
                job_id=job_id,
                doc_id=doc.id,
                final_state=final_state,
            )
            return {"status": "awaiting_review", "job_id": job_id}

        completed = await persist_completed_job(
            uow_factory=self._uow_factory,
            job_id=job_id,
            final_state=final_state,
            finalized_by="auto",
        )
        if completed:
            return {"status": "completed", "job_id": job_id}

        async with self._uow_factory() as uow:
            job = await uow.jobs.get(job_id)
            if job:
                job.status = _status("failed")
                job.error = "graph finished without final_json"
                job.finished_at = datetime.now(timezone.utc)
                await uow.jobs.update(job)
                await uow.audit.add(_audit("job.failed", job_id=job_id, doc_id=doc.id))
        return {"status": "failed", "job_id": job_id}



def _paused_for_human_review(graph: Any, config: dict, final_state: dict[str, Any]) -> bool:
    if final_state.get("final_json"):
        return False
    try:
        snapshot = graph.get_state(config)
        next_nodes = getattr(snapshot, "next", ()) or ()
        if "human_review" in next_nodes:
            return True
    except Exception:
        pass
    try:
        from app.graph.edges import route_after_validation

        return bool(final_state.get("validation_confidence") is not None and route_after_validation(final_state) == "human_review")
    except Exception:
        return False


def _review_reasons(final_state: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    overall = float(final_state.get("overall_confidence") or 0.0)
    if overall < _settings_threshold("auto_approve_threshold", 0.95):
        reasons.append(f"overall_confidence={overall:.2f} below auto approval threshold")
    if any((f or {}).get("severity") == "error" for f in final_state.get("findings", [])):
        reasons.append("validation has blocking errors")
    supervisor_plan = final_state.get("supervisor_plan") or {}
    reasons.extend(supervisor_plan.get("review_reasons") or [])
    return reasons or ["routed_by_supervisor"]


def _settings_threshold(name: str, default: float) -> float:
    try:
        from app.settings import get_settings

        return float(getattr(get_settings(), name))
    except Exception:
        return default


async def _mark_awaiting_review(*, uow_factory: Any, job_id: str, doc_id: str, final_state: dict[str, Any]) -> None:
    from app.agents.human_review_agent import build_payload

    reasons = _review_reasons(final_state)
    review_state = {
        **final_state,
        "requires_human_review": True,
        "human_review_reason": reasons,
    }
    payload = build_payload(review_state)
    async with uow_factory() as uow:
        job = await uow.jobs.get(job_id)
        doc = await uow.documents.get(doc_id)
        if doc and final_state.get("doc_type"):
            doc.doc_type = final_state["doc_type"]
            doc.classifier_confidence = final_state.get("classifier_confidence")
            await uow.documents.update(doc)
        if job:
            job.status = _status("awaiting_review")
            job.current_node = "human_review"
            job.progress_pct = 80
            job.metadata = {
                **(job.metadata or {}),
                "human_review": {
                    "reasons": reasons,
                    "payload": payload,
                    "overall_confidence": final_state.get("overall_confidence"),
                },
                "observability": build_observability(review_state),
                "supervisor_plan": final_state.get("supervisor_plan") or {},
            }
            await uow.jobs.update(job)
            await uow.audit.add(_audit("human_review.required", job_id=job_id, doc_id=doc_id, payload={"reasons": reasons}))

# ---------------------------------------------------------------- worker entry --

def process_document_job(job_id: str) -> dict:
    """RQ entry point — synchronous shim around the async use case.

    Imports inside the function body to avoid a circular import: this module
    is referenced by RQ's worker via dotted path.
    """
    from app.di import build_process_use_case

    use_case = build_process_use_case()
    return asyncio.run(use_case.execute(job_id))


# ---------------------------------------------------------------- helpers --

def _status(s: str):
    from app.domain.enums import JobStatus

    return JobStatus(s)


def _audit(event: str, *, job_id: str, doc_id: str | None = None, payload: dict | None = None):
    from app.domain.entities.audit import AuditEvent

    return AuditEvent(
        actor="worker",
        event=event,
        job_id=job_id,
        document_id=doc_id,
        payload=payload or {},
        created_at=datetime.now(timezone.utc),
    )



import asyncio  # late import to keep the module importable without an event loop



