# Production Runbook

## Resume And Retry

Use `POST /api/v1/jobs/{job_id}/resume` when a job is `failed` or `cancelled`.
The endpoint requeues the same job id, clears the previous error, records a
`job.resume_requested` audit event, and increments `jobs.extra.resume_attempts`.

The endpoint is intentionally conservative:

- `completed` jobs are returned as-is.
- `queued` and `running` jobs are returned as-is.
- `awaiting_review` jobs are not requeued, because doing so would bypass the
  human checkpoint. Submit `POST /api/v1/jobs/{job_id}/review` instead.

Finalization is idempotent. If a worker retries after a successful database write,
the finalizer detects the existing extraction result for the job and updates the
job metadata instead of inserting a duplicate result.

## Operational Metrics

Use `GET /api/v1/ops/metrics` for a compact production dashboard payload:

- `jobs_by_status`
- `active_jobs`
- `review_backlog`
- `failed_jobs`
- `generated_at`

These metrics are database-backed and safe to call from dashboards, smoke tests,
or deployment health checks.

## Readiness Checks

Use:

- `GET /api/v1/healthz` for process liveness.
- `GET /api/v1/readyz` for dependency readiness across Postgres, Redis, and
  Ollama.

`readyz` returns `degraded` instead of raising when a dependency is unavailable,
which makes it useful for debugging partial startup.
