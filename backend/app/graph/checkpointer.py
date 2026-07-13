"""Redis checkpointer shim for LangGraph human-in-the-loop resume.

LangGraph's built-in `langgraph-checkpoint` supports a Redis backend; this
shim provides a thin convenience wrapper that builds one from app settings.
The graph itself accepts a `checkpointer=` argument; callers can use either
this shim or pass `None` (which falls back to an in-memory saver).
"""

from __future__ import annotations

import logging
from typing import Any

from app.settings import get_settings

logger = logging.getLogger(__name__)


class RedisCheckpointerShim:
    """Builds a LangGraph-compatible Redis checkpointer.

    Tries langgraph-checkpoint's Redis backend first; on import failure, falls
    back to an in-memory saver. Either way, callers can pass this directly
    into `build_graph(checkpointer=...)`.
    """

    def __init__(self, redis_url: str | None = None) -> None:
        s = get_settings()
        self._url = redis_url or s.redis_url
        self._cp: Any = None
        try:
            from langgraph.checkpoint.redis import RedisCheckpointer  # type: ignore

            self._cp = RedisCheckpointer.from_url(self._url)
            logger.info("Redis checkpointer ready: %s", self._url)
        except Exception as e:
            logger.warning("Redis checkpointer unavailable (%s); using MemorySaver", e)
            from langgraph.checkpoint.memory import MemorySaver

            self._cp = MemorySaver()

    @property
    def backend(self) -> Any:
        return self._cp
