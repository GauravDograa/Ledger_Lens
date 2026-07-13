"""Shared job finalization helpers for initial and human-reviewed runs."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from app.domain.entities.audit import AuditEvent
from app.domain.entities.extraction_result import ExtractionResult
from app.domain.entities.validation import ValidationFinding
from app.domain.enums import DocType, JobStatus, Severity


def build_observability(final_state: dict[str, Any]) -> dict[str, Any]:
    steps = final_state.get("steps") or []
    latencies = [int(s.get("latency_ms") or 0) for s in steps if isinstance(s, dict)]
    findings = final_state.get("findings") or []
    return {
        "trace_id": final_state.get("trace_id"),
        "agent_trace": steps,
        "latency_ms_total": sum(latencies),
        "token_usage": final_state.get("token_usage") or {},
        "success_rate": 1.0 if final_state.get("final_json") else 0.0,
        "confidence": {
            "classifier": final_state.get("classifier_confidence"),
            "supervisor": final_state.get("supervisor_confidence"),
            "ocr": final_state.get("ocr_confidence"),
            "layout": final_state.get("layout_confidence"),
            "extraction": final_state.get("extraction_confidence"),
            "validation": final_state.get("validation_confidence"),
            "overall": final_state.get("overall_confidence"),
        },
        "mcp_tools": final_state.get("validation_tool_results") or [],
        "finding_counts": {
            "info": sum(1 for f in findings if (f or {}).get("severity") == "info"),
            "warning": sum(1 for f in findings if (f or {}).get("severity") == "warning"),
            "error": sum(1 for f in findings if (f or {}).get("severity") == "error"),
        },
    }


async def persist_completed_job(
    *,
    uow_factory: Any,
    job_id: str,
    final_state: dict[str, Any],
    finalized_by: str,
) -> bool:
    final = final_state.get("final_json") or {}
    if not final:
        return False

    async with uow_factory() as uow:
        job = await uow.jobs.get(job_id)
        if not job:
            raise LookupError(f"job {job_id} not found")
        doc = await uow.documents.get(job.document_id)
        if not doc:
            raise LookupError(f"document {job.document_id} not found")
        existing = await uow.extractions.get_by_job(job_id)
        if existing:
            job.status = JobStatus.COMPLETED
            job.current_node = "json_formatter"
            job.progress_pct = 100
            job.error = None
            job.metadata = {
                **(job.metadata or {}),
                "observability": build_observability(final_state),
                "supervisor_plan": final_state.get("supervisor_plan") or {},
                "finalization": {"idempotent_replay": True, "extraction_id": existing.id},
            }
            await uow.jobs.update(job)
            return True


        if final_state.get("doc_type"):
            doc.doc_type = DocType(final_state["doc_type"])
            doc.classifier_confidence = final_state.get("classifier_confidence")
            await uow.documents.update(doc)

        extraction_id = str(uuid.uuid4())
        payload = final.get("payload") or {}
        doc_type = final.get("doc_type") or (doc.doc_type.value if doc.doc_type else "unknown")
        schema_version = final.get("schema_version") or f"{doc_type}_v1"
        overall = float(final_state.get("overall_confidence") or 0.0)
        auto_approved = finalized_by == "auto"
        findings = final_state.get("findings") or []

        await uow.extractions.add(
            ExtractionResult(
                id=extraction_id,
                document_id=doc.id,
                job_id=job_id,
                schema_version=schema_version,
                payload={"doc_type": doc_type, "payload": payload},
                overall_confidence=overall,
                auto_approved=auto_approved,
                finalized_by=finalized_by,
                created_at=datetime.now(timezone.utc),
            )
        )

        vfs: list[ValidationFinding] = []
        for f in findings:
            try:
                vfs.append(
                    ValidationFinding(
                        rule_id=f.get("rule_id", "unknown"),
                        severity=Severity(f.get("severity", "info")),
                        message=f.get("message", ""),
                        field=f.get("field"),
                        expected=f.get("expected"),
                        actual=f.get("actual"),
                    )
                )
            except Exception:
                continue
        if vfs:
            await uow.findings.add_many(extraction_id, vfs)

        job.status = JobStatus.COMPLETED
        job.current_node = "json_formatter"
        job.progress_pct = 100
        job.finished_at = datetime.now(timezone.utc)
        job.metadata = {
            **(job.metadata or {}),
            "observability": build_observability(final_state),
            "supervisor_plan": final_state.get("supervisor_plan") or {},
        }
        await uow.jobs.update(job)
        await uow.audit.add(
            AuditEvent(
                actor="worker" if finalized_by == "auto" else "api",
                event="job.completed",
                job_id=job_id,
                document_id=doc.id,
                trace_id=final_state.get("trace_id"),
                payload={
                    "overall_confidence": overall,
                    "auto_approved": auto_approved,
                    "doc_type": doc_type,
                },
                created_at=datetime.now(timezone.utc),
            )
        )
    return True

