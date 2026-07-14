# LedgerLens AI

**Autonomous Enterprise Document Processing Platform** for invoices and business documents.

LedgerLens AI is built to look and feel like a production enterprise AI system, not a simple OCR demo. It combines a supervised LangGraph agent workflow, OCR, LLM extraction, MCP-style validation tools, human-in-the-loop review, observability, benchmark evaluation, and a secure Next.js operator console.

![LedgerLens AI Architecture](docs/assets/architecture.png)

## Why This Project Stands Out

- **Agentic workflow:** classifier, supervisor, OCR, layout, extraction, validation, review, and formatter agents.
- **Enterprise validation:** MCP-style GSTIN lookup, vendor database checks, ERP duplicate checks, and invoice total validation.
- **Human-in-the-loop:** low-confidence or risky cases pause for review and resume from graph checkpoints.
- **Production-style backend:** FastAPI, LangGraph, RQ, Redis, PostgreSQL, MinIO, Qdrant, Ollama, Alembic, Docker Compose.
- **Operations console:** login, upload, review, insights, exports, benchmarks, and admin-only routes.
- **Benchmark proof:** Indian electronics invoice dataset plus FATURA benchmark summaries surfaced directly in the UI.

## Demo Screens

| Upload Workflow | Human Review | Insights & Exports |
|---|---|---|
| ![Upload workflow](docs/assets/demo-upload.svg) | ![Human review](docs/assets/demo-review.svg) | ![Insights and exports](docs/assets/demo-insights.svg) |

## Architecture

LedgerLens uses a stateless API plus async workers. Uploaded PDFs are stored in MinIO, jobs are persisted in PostgreSQL, Redis/RQ dispatches work, and LangGraph coordinates agent execution. The validation layer is shaped like MCP tools so real enterprise systems can replace the offline adapters later.

```mermaid
flowchart TD
    A[User uploads PDF] --> B[Next.js Frontend Console]
    B --> C[FastAPI Backend]

    C --> D[Auth and Security]
    C --> E[(PostgreSQL: Jobs, Results, Audit)]
    C --> F[(MinIO: PDFs and Artifacts)]
    C --> G[Redis / RQ Queue]

    G --> H[RQ Worker]
    H --> I[LangGraph Agent Workflow]

    I --> J[Classifier Agent]
    J --> K[Supervisor Agent]
    K --> L[OCR Agent]
    L --> M[Layout Agent]
    M --> N[Extraction Agent]
    N --> O[Validation Agent]

    O --> P[MCP-Style Validation Tools]
    P --> Q[GSTIN Lookup]
    P --> R[Vendor DB Check]
    P --> S[ERP Duplicate Check]

    O --> T{Confidence OK?}
    T -->|Yes| U[JSON Formatter]
    T -->|No| V[Human Review Checkpoint]

    V --> B
    B --> W[Reviewer edits fields]
    W --> C
    C --> I

    U --> X[Structured Result]
    X --> E
    X --> B

    B --> Y[CSV Export]
    B --> Z[JSON Export]
    B --> AA[Printable HTML Export]

    C --> AB[Observability API]
    I --> AB
    H --> AB
    AB --> B
```

## Product Surface

- `/upload` - batch PDF upload with progress cards and visibility-aware polling.
- `/review` - editable GST/tax invoice form, line item table, findings, and generic non-GST editor.
- `/insights` - aggregate job table plus CSV, JSON, and printable HTML export.
- `/dashboard` - admin operations view for status and queue metrics.
- `/admin/benchmarks` - dataset results for Indian electronics invoices and FATURA.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 16, React 19, Tailwind CSS 4, Zustand, Lucide icons |
| API | FastAPI, Pydantic, bearer-token demo auth |
| Workflow | LangGraph, checkpointed job execution |
| Queue | Redis, RQ worker |
| Storage | PostgreSQL, MinIO, Qdrant |
| AI/OCR | Ollama, Surya OCR, GOT-OCR fallback path |
| Validation | MCP-style enterprise adapter layer |
| DevOps | Docker Compose, Alembic, pytest, ESLint |

## Local Login

Default demo credentials from `.env.example`:

```text
Email: admin@ledgerlens.ai
Password: LedgerLens@123
```

Change `DOCAI_ADMIN_PASSWORD` and `DOCAI_AUTH_SECRET` before exposing the app beyond local development.

## Quickstart With Docker

```bash
cd /d/AI/Enterprise_Agentic_AI_Document_Intelligence_Platform
cp .env.example .env
docker compose up -d --build
docker compose logs -f ollama-init
docker compose exec app alembic upgrade head
docker compose exec app python -m scripts.make_samples
```

Open the console at `http://localhost:3000`. The API runs at `http://localhost:8000/api/v1`.

## Mock API Demo Mode

If Docker Desktop is not running, you can still demo the frontend with the lightweight mock API:

```bash
cd backend
python dev_mock_api.py
```

Then start the frontend:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000` and sign in with the demo credentials.

## API Smoke Test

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

## Evaluation Results

The `/admin/benchmarks` page reads checked-in summaries from `frontend/public/evaluation`:

- **Indian electronics retail dataset:** 85 PDFs, 8 document classes, 100% classification accuracy, 85 extractable documents, 132 MCP validation calls, average confidence 94.82%.
- **FATURA benchmark pass:** 10,000 scanned/classified invoices with field coverage and validation metrics.

## Verification

```bash
cd frontend
npm run lint
npm run build

cd ..
python -m compileall -q backend/app backend/tests backend/dev_mock_api.py
python -m pytest backend/tests
```

Current local verification status:

- Frontend lint: passing
- Frontend production build: passing
- Backend compile: passing
- Backend tests: 9 passing
- Docker Compose config: valid

## Interview Docs

- `docs/demo-guide.md` - 30-45 minute walkthrough and talking points.
- `docs/resume-bullets.md` - role-specific resume bullets.
- `docs/deployment-and-security.md` - deployment options and security hardening checklist.
- `docs/architecture.md` - deeper system architecture explanation.
- `docs/production-runbook.md` - operations and recovery notes.

## Repository Layout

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
  components/     shell and UI primitives
  hooks/          polling, visibility, object URL helpers
  lib/            API client, auth storage, exports, shared types
  stores/         upload state store
```

## Make Targets

```bash
make up           # build + start
make down         # stop
make logs         # app + worker tail
make migrate      # alembic upgrade head
make samples      # generate sample GST invoices
make pull-models  # re-run ollama-init idempotently
```