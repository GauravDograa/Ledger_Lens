# Demo Guide

Use this guide to present LedgerLens AI in a 30-45 minute interview.

## One-Minute Pitch

LedgerLens AI is an autonomous enterprise document processing platform for invoices and business documents. It uses a supervised LangGraph workflow to classify documents, run OCR, extract structured fields, validate them with MCP-style enterprise tools, pause for human review when confidence is low, and expose operational metrics in a secure console.

## Live Demo Flow

1. Open `http://localhost:3000`.
2. Sign in with the local demo admin account.
3. Go to `Upload` and batch upload PDFs.
4. Watch independent progress cards and job status polling.
5. Open `Review` and edit a GST invoice field or line item.
6. Submit corrections and explain how the graph resumes from the checkpoint.
7. Open `Insights` and export CSV, JSON, and printable HTML.
8. Open `Benchmarks` to show the Indian electronics and FATURA dataset results.

## Talking Points

- Supervisor agent: explains which specialist agents and validation tools should run.
- MCP validation: offline adapter mirrors real GSTIN, vendor master, and ERP duplicate checks.
- Human-in-loop: low confidence routes to review instead of silently producing bad output.
- Async architecture: API enqueues work, RQ workers execute graph runs, Postgres persists jobs and results.
- Observability: job status exposes trace id, progress, current node, findings, and metrics.
- Frontend operations: upload, review, export, benchmarks, and admin-only routes.

## Expected Questions

**Why not just call an LLM once?**

Enterprise extraction needs traceability, validation, retry/resume, and review. A single prompt cannot provide durable workflow guarantees or operational visibility.

**Where would MCP plug in for real systems?**

`backend/app/infrastructure/mcp/enterprise_tools.py` can be replaced by actual MCP clients for GSTIN lookup, vendor master, ERP invoice duplicate checks, or policy systems.

**How does it scale?**

The API remains stateless. Work is queued in Redis/RQ, artifacts live in MinIO, state lives in Postgres, and graph checkpoints allow resume/retry without restarting the whole pipeline.

**What would you improve next?**

Real OAuth/JWT auth, backend role enforcement, cloud deployment, model cost dashboards, and OCR benchmark regression tests.
