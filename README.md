# LedgerLens AI

**AI-powered document processing system for invoices and business documents.**

LedgerLens AI lets a user upload PDF documents, automatically classify them, extract useful fields, validate the extracted data, send doubtful cases for human review, and export the final results. The project is built like a real-world full-stack AI application with a backend, worker queue, database, storage, agent workflow, and dashboard UI.

![LedgerLens AI Architecture](docs/assets/architecture.png)

## Project Overview

This project shows how an AI document-processing system can work from end to end:

- **Upload documents:** users can upload single or multiple PDF files from the web dashboard.
- **Classify documents:** the system identifies what type of document was uploaded.
- **Extract information:** OCR and AI agents extract fields such as invoice number, dates, parties, totals, taxes, and line items.
- **Validate results:** extracted data is checked using business rules and external-system style validation tools.
- **Human review:** low-confidence results can be edited and approved by a reviewer.
- **Export output:** final results can be downloaded as CSV, JSON, or printable HTML.
- **Track performance:** the dashboard shows job status, progress, benchmark results, and operational metrics.

## What I Built

- A **Next.js frontend** for upload, review, insights, exports, and benchmark views.
- A **FastAPI backend** with authentication, document APIs, job APIs, review APIs, and metrics APIs.
- A **LangGraph agent workflow** for classification, OCR, extraction, validation, review, and final formatting.
- An **async processing system** using Redis and RQ workers.
- **Storage and database layers** using PostgreSQL, MinIO, and Qdrant.
- A **mock API mode** so the frontend can be demonstrated even without Docker running.
- Evaluation summaries from **10,085 processed documents** shown inside the UI.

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
- `/admin/benchmarks` - benchmark results from 10,085 processed documents.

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

Open `http://localhost:3000`.

## Evaluation Results

The benchmark page summarizes extraction and classification results from **10,085 processed documents**.

- **Focused invoice/business-document evaluation:** 85 PDFs, 8 document classes, 100% classification accuracy, 85 extractable documents, 132 MCP validation calls, average confidence 94.82%.
- **Large-scale invoice evaluation:** 10,000 scanned and classified invoices with field coverage and validation metrics.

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

## License

This project is licensed under the MIT License. Copyright (c) 2026 Gaurav Dogra.
