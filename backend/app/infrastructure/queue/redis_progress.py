"""Redis-backed progress writer — `job:{id}:progress` hash + simple pubsub."""

from __future__ import annotations

import json
import logging
import time
from typing import Any

import redis

logger = logging.getLogger(__name__)


class RedisProgress:
    def __init__(self, redis_url: str) -> None:
        self._url = redis_url
        self._client: redis.Redis | None = None

    def _ensure(self) -> redis.Redis:
        if self._client is None:
            self._client = redis.from_url(self._url, decode_responses=True)
        return self._client

    @staticmethod
    def _key(job_id: str) -> str:
        return f"job:{job_id}:progress"

    def write(self, job_id: str, **fields: Any) -> None:
        c = self._ensure()
        k = self._key(job_id)
        ts = int(time.time())
        payload = {k_: v for k_, v in fields.items() if v is not None}
        payload["ts"] = ts
        c.hset(k, mapping=payload)
        c.expire(k, 7 * 24 * 3600)
        # publish for any long-pollers
        c.publish(f"job:{job_id}:events", json.dumps(payload, default=str))
        logger.debug("progress: %s -> %s", k, payload)

    def read(self, job_id: str) -> dict[str, Any]:
        c = self._ensure()
        k = self._key(job_id)
        out = c.hgetall(k) or {}
        out["ts"] = int(out.get("ts", "0"))
        return out
