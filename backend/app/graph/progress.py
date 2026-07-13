"""Per-job progress bus — thin wrapper around RedisProgress for nodes."""

from __future__ import annotations

from typing import Any

from app.infrastructure.queue.redis_progress import RedisProgress


class ProgressBus:
    def __init__(self, progress: RedisProgress) -> None:
        self._p = progress

    def node(self, job_id: str, name: str, **fields: Any) -> None:
        self._p.write(job_id, current_node=name, event=f"node.{name}", **fields)

    def read(self, job_id: str) -> dict[str, Any]:
        return self._p.read(job_id)
