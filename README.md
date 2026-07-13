# LedgerLens AI

An autonomous enterprise document processing platform for invoices and business documents. LedgerLens AI combines a supervisor agent, specialist OCR/extraction/validation agents, MCP-style enterprise checks, human-in-the-loop review, and observability into one production-style system.

## What it demonstrates

- FastAPI backend with clean domain/application/infrastructure/presentation layers
- LangGraph document workflow with resume-ready checkpoints
- Supervisor agent that routes by document type, confidence, and validation risk
- OCR and LLM extraction pipeline for invoices, POs, receipts, challans, statements, insurance docs, and medical bills
- MCP-style validation hooks for GSTIN, vendor, ERP, totals, and schema checks
- Human review queue for low-confidence or high-risk documents
- Operational metrics: status counts, latency, token usage, success rate, review rate
- Secure operator console with bearer-token login
- Next.js frontend styled after the Liqo inventory dashboard shell

## Local login

Default demo credentials from `.env.example`:

```text
Email: admin@ledgerlens.ai
Password: LedgerLens@123
```

Change `DOCAI_ADMIN_PASSWORD` and `DOCAI_AUTH_SECRET` before exposing the app beyond local development.

## Quickstart

```bash
cd /d/AI/Enterprise_Agentic_AI_Document_Intelligence_Platform
cp .env.example .env
docker compose up -d --build
docker compose logs -f ollama-init
docker compose exec app alembic upgrade head
docker compose exec app python -m scripts.make_samples
```

Open the console at `http://localhost:3000`. After login, the primary workflow starts at `/upload`; review/edit lives at `/review`, exports live at `/insights`, operations at `/dashboard`, and dataset benchmarks at `/admin/benchmarks`. The API runs at `http://localhost:8000/api/v1`.

## API smoke test

```bash
TOKEN=$(curl -sS -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin@ledgerlens.ai","password":"LedgerLens@123"}' | python -c "import json,sys; print(json.load(sys.stdin)['access_token'])")

curl -sS -X POST http://localhost:8000/api/v1/documents \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@samples/gst_invoice_clean.pdf;type=application/pdf"

curl -sS http://localhost:8000/api/v1/ops/metrics \
  -H "Authorization: Bearer $TOKEN"
```

## Evaluation results surfaced in UI

The `/admin/benchmarks` page reads checked-in summaries from `frontend/public/evaluation`:

- Indian electronics retail dataset: 85 PDFs, 8 document classes, 100% classification accuracy, 85 extractable documents, 132 MCP validation calls, average confidence 94.82%.
- FATURA benchmark pass: 10,000 scanned/classified invoices with field coverage and validation metrics.


## Interview Docs

- `docs/demo-guide.md` — 30-45 minute interview walkthrough and talking points.
- `docs/resume-bullets.md` — role-specific resume bullets.
- `docs/deployment-and-security.md` — deployment options and security hardening checklist.
## Make Targets

```bash
make up           # build + start
make down         # stop
make logs         # app + worker tail
make migrate      # alembic upgrade head
make samples      # generate sample GST invoices
make pull-models  # re-run ollama-init idempotently
```

## Layout

```text
backend/app/
  domain/         pure entities and enums
  application/    use cases, ports, DTOs
  infrastructure/ MinIO, Postgres, RQ, Ollama, OCR, validators
  agents/         supervisor and specialist agents
  graph/          LangGraph state machine and checkpoints
  presentation/   FastAPI routers and error handling

frontend/src/
  app/            Next.js routes for login, upload, review, insights, ops, benchmarks
  components/     Liqo-style shell and UI primitives
  lib/            API client, auth storage, shared types
```