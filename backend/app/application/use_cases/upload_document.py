"""Upload a document, persist a queued job, enqueue processing."""

from __future__ import annotations

import hashlib
import logging
import uuid
from dataclasses import dataclass
from typing import Any

from app.domain.entities.document import Document
from app.domain.entities.job import Job
from app.domain.enums import JobStatus

logger = logging.getLogger(__name__)


@dataclass
class UploadResult:
    document_id: str
    job_id: str
    status_url: str


class UploadDocumentUseCase:
    def __init__(self, *, storage: Any, queue: Any, uow_factory: Any, api_prefix: str) -> None:
        self._storage = storage
        self._queue = queue
        self._uow_factory = uow_factory
        self._api_prefix = api_prefix.rstrip("/")

    async def execute(
        self, *, filename: str, mime_type: str, data: bytes
    ) -> UploadResult:
        if not data:
            raise ValueError("empty file")
        if mime_type and mime_type not in ("application/pdf", "application/octet-stream"):
            logger.info("non-pdf mime=%s; attempting anyway", mime_type)

        sha = hashlib.sha256(data).hexdigest()
        doc_id = str(uuid.uuid4())
        job_id = str(uuid.uuid4())
        object_key = f"raw/{doc_id}.pdf"

        # 1) Check dedup
        async with self._uow_factory() as uow:
            existing = await uow.documents.get_by_sha(sha)
            if existing:
                # Reuse the existing document but enqueue a new job.
                doc_id = existing.id
                object_key = existing.object_key

        # 2) Persist (idempotent on sha256)
        async with self._uow_factory() as uow:
            doc = await uow.documents.get(doc_id)
            if doc is None:
                doc = Document(
                    id=doc_id,
                    object_key=object_key,
                    original_filename=filename or "untitled.pdf",
                    mime_type=mime_type or "application/pdf",
                    size_bytes=len(data),
                    sha256=sha,
                )
                await uow.documents.add(doc)
                await uow.audit.add(
                    _audit("upload", doc_id=doc_id, job_id=None, payload={"size": len(data), "filename": filename})
                )
            job = Job(id=job_id, document_id=doc_id, status=JobStatus.QUEUED)
            await uow.jobs.add(job)
            await uow.audit.add(_audit("job.queued", doc_id=doc_id, job_id=job_id))

        # 3) Put bytes
        try:
            self._storage.put_bytes(object_key, data, content_type=mime_type or "application/pdf")
        except Exception as e:
            logger.error("minio upload failed: %s", e)
            # Mark job failed
            async with self._uow_factory() as uow:
                job = await uow.jobs.get(job_id)
                if job:
                    job.status = JobStatus.FAILED
                    job.error = f"upload to object store failed: {e}"
                    await uow.jobs.update(job)
            raise

        # 4) Enqueue
        handle = self._queue.enqueue("app.application.use_cases.process_document.process_document_job", job_id)

        return UploadResult(
            document_id=doc_id,
            job_id=job_id,
            status_url=f"{self._api_prefix}/jobs/{job_id}",
        )


def _audit(event: str, *, doc_id: str | None, job_id: str | None, payload: dict | None = None):
    from datetime import datetime, timezone

    from app.domain.entities.audit import AuditEvent

    return AuditEvent(
        actor="api",
        event=event,
        document_id=doc_id,
        job_id=job_id,
        payload=payload or {},
        created_at=datetime.now(timezone.utc),
    )
