"""Tiny local API shim for frontend demos when Docker services are not running."""

from __future__ import annotations

import json
import os
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse


# In-memory job store used by the state walk. Keyed by job_id.
JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.RLock()
JOB_TTL_SECONDS = 60  # how long a stubbed job stays in memory
WALK_INTERVAL_SECONDS = 2  # state walk cadence

GST_INVOICE_PAYLOAD = {
    "invoice_number": "INV-DEMO-001",
    "invoice_date": "2026-07-10",
    "seller_name": "Acme Electronics Pvt Ltd",
    "seller_gstin": "27AAACR1234D1Z5",
    "seller_address": "Plot 12, MIDC, Andheri East, Mumbai 400093",
    "buyer_name": "Northwind Retail",
    "buyer_gstin": "27AAACN9999B1Z3",
    "buyer_address": "21, Connaught Place, New Delhi 110001",
    "place_of_supply": "Maharashtra",
    "line_items": [
        {
            "sl_no": 1,
            "description": "Bluetooth speaker, black",
            "hsn_sac": "8518",
            "quantity": 4.0,
            "unit_price": 1499.0,
            "discount": 0.0,
            "taxable_value": 5996.0,
            "cgst_rate": 9.0,
            "cgst_amount": 539.64,
            "sgst_rate": 9.0,
            "sgst_amount": 539.64,
            "igst_rate": 0.0,
            "igst_amount": 0.0,
            "total": 7075.28,
        },
        {
            "sl_no": 2,
            "description": "USB-C charger 65W",
            "hsn_sac": "8504",
            "quantity": 10.0,
            "unit_price": 799.0,
            "discount": 50.0,
            "taxable_value": 7940.0,
            "cgst_rate": 9.0,
            "cgst_amount": 714.6,
            "sgst_rate": 9.0,
            "sgst_amount": 714.6,
            "igst_rate": 0.0,
            "igst_amount": 0.0,
            "total": 9369.2,
        },
    ],
    "subtotal": 13936.0,
    "total_discount": 50.0,
    "total_tax": 2508.48,
    "cgst_total": 1254.24,
    "sgst_total": 1254.24,
    "igst_total": 0.0,
    "round_off": 0.0,
    "grand_total": 16444.48,
    "amount_in_words": "Sixteen Thousand Four Hundred Forty Four Rupees and Forty Eight Paise",
    "currency": "INR",
    "irn": "demo-irn-001",
    "ack_number": "ACK-20260710-0001",
    "ack_date": "2026-07-10",
}

PURCHASE_ORDER_PAYLOAD = {
    "po_number": "PO-DEMO-002",
    "po_date": "2026-07-12",
    "vendor_name": "Quickoffice Supplies",
    "vendor_email": "sales@quickoffice.example",
    "delivery_by": "2026-07-25",
    "items": [
        {"sku": "A4-PAPER-500", "qty": 20, "unit_price": 240.0},
        {"sku": "WHITEBOARD-MARKER", "qty": 50, "unit_price": 35.0},
    ],
    "total_value": 6550.0,
    "currency": "INR",
}


def _walk_job(job_id: str) -> None:
    """Deterministic state walk: processing -> awaiting_review -> completed."""
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if not job:
            return
        state = job.get("state", "processing")
        if state == "processing":
            # First tick: classify + extract.
            job["progress_pct"] = 40
            job["current_node"] = "classifier"
            job["state"] = "extracting"
        elif state == "extracting":
            job["progress_pct"] = 75
            job["current_node"] = "extractor"
            job["state"] = "validating"
        elif state == "validating":
            job["progress_pct"] = 95
            job["current_node"] = "validator"
            job["state"] = "review"
        elif state == "review":
            job["state"] = "done"
            job["status"] = "awaiting_review"
            job["progress_pct"] = 100
            job["current_node"] = "json_formatter"
        elif state == "done":
            return  # terminal


def _ensure_job(job_id: str) -> dict:
    now = time.time()
    with JOBS_LOCK:
        existing = JOBS.get(job_id)
        if existing and now - existing.get("created_ts", now) < JOB_TTL_SECONDS:
            _walk_job(job_id)
            return existing
        # Fresh job.
        job = {
            "id": job_id,
            "document_id": f"doc-{job_id}",
            "status": "processing",
            "current_node": "router",
            "progress_pct": 10,
            "doc_type": None,
            "classifier_confidence": None,
            "trace_id": f"trace-{job_id}",
            "created_at": "2026-07-13T13:30:00+05:30",
            "updated_at": "2026-07-13T13:30:00+05:30",
            "requires_human_review": False,
            "human_review_reason": None,
            "result": None,
            "state": "processing",
            "created_ts": now,
        }
        JOBS[job_id] = job
        _walk_job(job_id)
        return job


def _build_result_for(job: dict) -> dict:
    job_id = job["id"]
    doc_type = job.get("doc_type")
    if not doc_type:
        # Heuristic: rotate through doc types for the demo.
        bucket = sum(ord(c) for c in job_id) % 3
        doc_type = "gst_invoice" if bucket == 0 else "purchase_order" if bucket == 1 else "tax_invoice"
        job["doc_type"] = doc_type
    if doc_type in ("gst_invoice", "tax_invoice"):
        payload = GST_INVOICE_PAYLOAD
    else:
        payload = PURCHASE_ORDER_PAYLOAD
    return {
        "job_id": job_id,
        "document_id": job.get("document_id", f"doc-{job_id}"),
        "doc_type": doc_type,
        "schema_version": "v1",
        "payload": payload,
        "findings": [
            {"field": "line_items.0.taxable_value", "severity": "info", "message": "Computed from unit price * quantity."},
        ],
        "overall_confidence": 0.92,
        "auto_approved": False,
        "finalized_by": "extractor-agent",
        "finalized_at": "2026-07-13T13:30:00+05:30",
    }


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Access-Control-Allow-Origin", "http://localhost:3000")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send(204, {})

    def _authed(self) -> bool:
        return bool(self.headers.get("Authorization", ""))

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/v1/healthz":
            self._send(200, {"status": "ok"})
            return
        if path == "/api/v1/auth/me":
            self._send(200, {"username": "admin@ledgerlens.ai", "role": os.getenv("LEDGERLENS_MOCK_ROLE", "admin")})
            return
        if path == "/api/v1/ops/metrics":
            with JOBS_LOCK:
                items = list(JOBS.values())
            jobs_by_status: dict[str, int] = {}
            for job in items:
                jobs_by_status[job.get("status", "unknown")] = jobs_by_status.get(job.get("status", "unknown"), 0) + 1
            self._send(
                200,
                {
                    "generated_at": "2026-07-13T13:30:00+05:30",
                    "jobs_by_status": jobs_by_status or {"completed": 0, "awaiting_review": 0, "failed": 0},
                    "active_jobs": sum(1 for j in items if j.get("status") in ("queued", "processing")),
                    "review_backlog": sum(1 for j in items if j.get("status") == "awaiting_review"),
                    "failed_jobs": sum(1 for j in items if j.get("status") == "failed"),
                },
            )
            return
        if path == "/api/v1/jobs":
            # Walk a deterministic page of demo jobs so the list is non-empty.
            demo_ids = [
                "demo-gst-invoice-001",
                "demo-po-002",
                "demo-tax-invoice-003",
            ]
            for job_id in demo_ids:
                _ensure_job(job_id)
            with JOBS_LOCK:
                items = []
                params = dict(part.split("=", 1) for part in parsed.query.split("&") if "=" in part)
                requested_status = params.get("status")
                for job_id in demo_ids:
                    job = JOBS.get(job_id)
                    if job and (not requested_status or job.get("status") == requested_status):
                        items.append({k: v for k, v in job.items() if k not in ("state", "result", "created_ts")})
            self._send(
                200,
                {
                    "items": items,
                    "page": 1,
                    "page_size": 30,
                    "total": len(items),
                },
            )
            return
        if path.startswith("/api/v1/jobs/") and path.endswith("/result"):
            job_id = path[len("/api/v1/jobs/"):-len("/result")]
            job = _ensure_job(job_id)
            if job.get("status") not in ("awaiting_review", "completed"):
                # Frontend treats 404 as "not ready yet" and shows a friendly state.
                self._send(404, {"detail": f"Result for {job_id} is not ready yet (status={job.get('status')})."})
                return
            result = job.get("result") or _build_result_for(job)
            job["result"] = result
            self._send(200, result)
            return
        if path.startswith("/api/v1/jobs/"):
            job_id = path[len("/api/v1/jobs/"):]
            job = _ensure_job(job_id)
            payload = {k: v for k, v in job.items() if k not in ("state", "result", "created_ts")}
            self._send(200, payload)
            return
        self._send(404, {"detail": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/v1/auth/login":
            self._send(
                200,
                {
                    "access_token": "dev-demo-token",
                    "token_type": "bearer",
                    "expires_in": 43200,
                    "user": {"username": "admin@ledgerlens.ai", "role": os.getenv("LEDGERLENS_MOCK_ROLE", "admin")},
                },
            )
            return
        if path == "/api/v1/documents":
            job_id = f"job-{uuid.uuid4().hex[:8]}"
            _ensure_job(job_id)
            self._send(
                202,
                {
                    "document_id": f"doc-{job_id}",
                    "job_id": job_id,
                    "status_url": f"/api/v1/jobs/{job_id}",
                },
            )
            return
        if path.startswith("/api/v1/jobs/") and path.endswith("/review"):
            job_id = path[len("/api/v1/jobs/"):-len("/review")]
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            try:
                body = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                body = {}
            with JOBS_LOCK:
                job = JOBS.get(job_id)
                if job:
                    job["status"] = "completed"
                    job["state"] = "done"
                    job["progress_pct"] = 100
                    job["current_node"] = "review"
            self._send(200, {"ok": True, "job_id": job_id, "decision": body.get("decision", "corrections")})
            return
        if path.startswith("/api/v1/jobs/") and path.endswith("/resume"):
            job_id = path[len("/api/v1/jobs/"):-len("/resume")]
            with JOBS_LOCK:
                job = JOBS.get(job_id)
                if job:
                    job["state"] = "processing"
                    job["status"] = "processing"
                    job["progress_pct"] = 10
                    job["current_node"] = "router"
            self._send(200, {"ok": True, "job_id": job_id})
            return
        self._send(404, {"detail": "not found"})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", 8000), Handler)
    print("LedgerLens dev mock API running on http://localhost:8000", flush=True)
    server.serve_forever()
