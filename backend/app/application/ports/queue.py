"""Queue port — async job submission."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable


@dataclass
class EnqueueHandle:
    job_id: str
    queue_name: str
    native_id: str  # RQ job id


@runtime_checkable
class JobQueue(Protocol):
    def enqueue(self, fn_name: str, *args: Any, **kwargs: Any) -> EnqueueHandle: ...
    def get(self, native_id: str) -> Any: ...
