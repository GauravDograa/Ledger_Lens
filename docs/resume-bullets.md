# Resume Bullets

Use or adapt these bullets depending on the role.

## AI Engineer

- Built LedgerLens AI, an autonomous enterprise document processing platform using FastAPI, LangGraph, OCR, and local LLMs to classify, extract, validate, and review business documents.
- Implemented a supervisor-agent workflow that dynamically routes documents through specialist OCR, extraction, validation, JSON formatting, and human-review nodes based on document type and confidence.
- Designed MCP-style validation adapters for GSTIN, vendor master, ERP duplicate checks, and deterministic invoice-total validation, enabling production-like external system verification.
- Created evaluation pipelines for Indian retail/electronics invoices and FATURA-style invoice benchmarks, surfacing classification accuracy, extractability, confidence, and validation metrics in the UI.

## Backend / Platform Engineer

- Designed a layered FastAPI backend with domain, application, infrastructure, graph, and presentation boundaries, backed by Postgres, Redis/RQ, MinIO, Qdrant, and Docker Compose.
- Added resume-ready LangGraph checkpointing and human-in-the-loop review APIs so low-confidence jobs can pause, accept corrections, and continue through finalization.
- Implemented operational endpoints for job status, results, readiness, and aggregate metrics to support production monitoring and debugging.

## Full-Stack Engineer

- Built a Next.js operator console with secure login, role-gated admin routes, batch upload, live polling, review/edit forms, benchmark dashboards, and CSV/JSON/print exports.
- Implemented accessible reusable UI primitives, upload progress tracking, visibility-aware polling, toast notifications, and Excel-friendly CSV generation with RFC 4180 escaping.

## Interview Short Version

Built an enterprise AI document-processing platform, not just an OCR demo: multi-agent LangGraph workflow, MCP-style validation, human review, observability, async processing, benchmarks, and a production-style Next.js operations console.
