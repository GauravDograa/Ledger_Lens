"""RQ worker entry point.

`rq worker documents --url redis://...` runs `run_worker` from this module.
The actual job function is referenced by the dotted path
`app.application.use_cases.process_document.process_document_job` so that
workers can call it without importing the di module on startup.
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)


def main() -> None:
    """Provide a programmatic entry point for `python -m app.worker.run`.

    In docker-compose, the container runs:
        rq worker documents --url redis://redis:6379/0
    so this function is optional (used by `make shell-worker`).
    """
    import redis
    from rq import Queue, Worker

    url = os.environ.get("DOCAI_REDIS_HOST", "redis")
    redis_url = f"redis://{url}:6379/0"
    conn = redis.from_url(redis_url)
    queue = Queue("documents", connection=conn)
    worker = Worker([queue], connection=conn, name="docai-worker")
    logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(name)s | %(message)s")
    logger.info("rq worker starting on %s", redis_url)
    worker.work(with_scheduler=False)


if __name__ == "__main__":  # pragma: no cover
    main()
