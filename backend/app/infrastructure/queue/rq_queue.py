"""RQ-backed job queue adapter."""

from __future__ import annotations

import logging
from typing import Any

import redis
from rq import Queue

from app.application.ports.queue import EnqueueHandle, JobQueue

logger = logging.getLogger(__name__)


class RQJobQueue:
    def __init__(self, redis_url: str, queue_name: str) -> None:
        self._redis_url = redis_url
        self._queue_name = queue_name
        self._conn: redis.Redis | None = None
        self._q: Queue | None = None

    def _ensure(self) -> None:
        if self._q is None:
            self._conn = redis.from_url(self._redis_url)
            self._q = Queue(self._queue_name, connection=self._conn)
            logger.info("rq queue ready: %s @ %s", self._queue_name, self._redis_url)

    def enqueue(self, fn_name: str, *args: Any, **kwargs: Any) -> EnqueueHandle:
        self._ensure()
        assert self._q is not None
        # RQ accepts dotted module paths that the worker has imported.
        job = self._q.enqueue(fn_name, *args, **kwargs)
        return EnqueueHandle(
            job_id=job.id, queue_name=self._queue_name, native_id=job.id
        )

    def get(self, native_id: str) -> Any:
        from rq.job import Job  # local import to keep import surface small

        self._ensure()
        assert self._conn is not None
        return Job.fetch(native_id, connection=self._conn)
