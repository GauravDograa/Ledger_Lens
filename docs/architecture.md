# Architecture

This project is positioned as an Autonomous Enterprise Document Processing Platform.
It is more than OCR plus extraction: each document runs through a supervised,
auditable agent workflow with validation, review checkpoints, and operational
telemetry.

## Runtime Flow

1. `POST /api/v1/documents` stores the PDF in MinIO, creates a `queued` job, and
   enqueues RQ work.
2. The worker downloads the PDF and starts a LangGraph run with a stable
   `thread_id` equal to the job id.
3. The graph executes:
   `classifier -> supervisor -> ocr -> layout -> extraction -> validation`.
4. The supervisor records which specialist agents and MCP validation tools are
   relevant for the document type and current confidence.
5. Validation combines deterministic rules with MCP-style enterprise checks:
   GSTIN lookup, vendor database lookup, and ERP duplicate check.
6. The graph routes to either:
   `json_formatter -> END`, for auto-approved cases, or
   `human_review`, where LangGraph pauses before the node.
7. Low-confidence or invalid cases are persisted as `awaiting_review`; the API
   exposes the review payload and reasons in job status.
8. `POST /api/v1/jobs/{job_id}/review` writes corrections, resumes the graph,
   formats the final JSON, and persists the completed extraction result.

## Supervisor Agent

The supervisor is implemented in `backend/app/agents/supervisor_agent.py` and
wired as a first-class LangGraph node. It does not replace the deterministic
backbone; it records the dynamic plan that production systems use for routing:

- which specialist extractors are relevant;
- which enterprise validation tools should run;
- whether the classifier confidence or document type should bias the run toward
  human review.

This makes the orchestration explainable and gives interviewers a concrete
system-design hook for discussing multi-agent routing.

## MCP-Style Validation

`backend/app/infrastructure/mcp/enterprise_tools.py` is an offline adapter that
matches the shape of real MCP tools. The validation agent calls it for GSTIN,
vendor-master, and ERP duplicate checks. In production, these methods can be
backed by real MCP servers without changing the validation agent contract.

## Human In The Loop

The graph is compiled with `interrupt_before=["human_review"]`. When validation
routes to review, the worker detects the paused state, stores the review payload
in `jobs.extra`, and marks the job `awaiting_review`. Human corrections resume
the same graph checkpoint and flow into the JSON formatter.

## Observability

Every status response can include an `observability` object from `jobs.extra`:

- per-agent trace events;
- aggregate latency;
- confidence breakdown;
- MCP tool outcomes;
- validation finding counts;
- a placeholder for token usage when model adapters emit it.

The same trace id is persisted on the job and audit records, so a single
document run can be followed across API, worker, graph, and database writes.
