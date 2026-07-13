"""Evaluate the platform logic on a small FATURA invoice subset.

This is an offline benchmark harness: it uses FATURA's public annotations as
oracle OCR text, converts the invoice images to one-page PDFs, runs supervisor
and validation logic, and writes a standalone HTML results UI.
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.agents import supervisor_agent, validation_agent
from app.agents.base import AgentContext


SUBSET = ROOT / "data" / "evaluation" / "fatura" / "subset" / "invoices_dataset_final"
OUT = ROOT / "data" / "evaluation" / "fatura" / "results"
PDF_DIR = OUT / "pdfs"
REPORT = OUT / "index.html"
JSON_REPORT = OUT / "results.json"


@dataclass
class EvalResult:
    document_id: str
    image_path: str
    pdf_path: str
    split: str
    word_count: int
    doc_type: str
    supervisor_specialists: list[str]
    mcp_tools: list[dict[str, Any]]
    fields: dict[str, Any]
    findings: list[dict[str, Any]]
    validation_confidence: float
    overall_confidence: float
    route: str
    latency_ms: int


class _LLM:
    async def chat(self, *args, **kwargs):
        return SimpleNamespace(parsed={"commentary": "OK"}, text='{"commentary":"OK"}', raw={})


def _ctx(doc_id: str) -> AgentContext:
    return AgentContext(
        job_id=f"eval-{doc_id}",
        document_id=doc_id,
        trace_id=f"eval-{doc_id}",
        settings=SimpleNamespace(
            human_review_threshold=0.85,
            auto_approve_threshold=0.95,
            ollama_text_model="offline-oracle",
        ),
        llm=_LLM(),
        ocr=None,
        storage=None,
        progress=None,
        uow_factory=None,
    )


def _annotation_files() -> list[Path]:
    ann_dir = SUBSET / "Annotations" / "layoutlm_HF_format"
    return sorted(ann_dir.glob("*.json"))


def _image_for(annotation: dict[str, Any]) -> Path:
    return SUBSET / "images" / annotation["path"]


def _convert_to_pdf(image: Path, doc_id: str) -> Path:
    from PIL import Image

    PDF_DIR.mkdir(parents=True, exist_ok=True)
    out = PDF_DIR / f"{doc_id}.pdf"
    if out.exists():
        return out
    img = Image.open(image).convert("RGB")
    img.save(out, "PDF", resolution=150.0)
    return out


def _clean_amount(value: str | None) -> float | None:
    if not value:
        return None
    match = re.search(r"\d+(?:\.\d+)?", value.replace(",", ""))
    return float(match.group(0)) if match else None


def _find_after(words: list[str], labels: list[str], *, markers: list[str], window: int = 5) -> str | None:
    lowered = [w.lower() for w in words]
    for i, word in enumerate(lowered):
        if word in markers:
            tail = words[i + 1 : i + 1 + window]
            tail = [t for t in tail if re.search(r"[A-Za-z0-9]", t)]
            if tail:
                return " ".join(tail)
    return None


def _extract_fields(words: list[str], tags: list[int]) -> dict[str, Any]:
    text = " ".join(words)
    invoice_match = re.search(r"\bINV[0-9A-Z-]+\b", text, re.IGNORECASE)
    date_match = re.search(r"\b\d{2}-[A-Za-z]{3}-\d{4}\b", text)
    gstin_match = re.search(r"\b[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b", text)
    explicit_bad_gstin = re.search(r"\b[A-Z0-9@]{10,20}\b", text)

    total = None
    for i, word in enumerate(words):
        if word.upper() in {"TOTAL", "SUB_TOTAL"}:
            for candidate in words[i + 1 : i + 6]:
                total = _clean_amount(candidate)
                if total is not None:
                    break
        if total is not None:
            break

    seller_name = _find_after(words, [str(t) for t in tags], markers=["seller", "vendor", "from"], window=4)
    if not seller_name:
        seller_name = _find_after(words, [str(t) for t in tags], markers=["buyer"], window=3)
    if not seller_name:
        seller_name = "Unknown FATURA Vendor"

    subtotal = None
    tax = None
    for i, word in enumerate(words):
        if word.upper() == "SUB_TOTAL":
            subtotal = _clean_amount(" ".join(words[i + 1 : i + 4]))
        if word.upper() in {"TAX", "VAT"} and tax is None:
            tax = _clean_amount(" ".join(words[i + 1 : i + 5]))

    grand_total = total
    if subtotal is None and grand_total is not None:
        subtotal = grand_total
    if tax is None:
        tax = 0.0

    return {
        "invoice_number": invoice_match.group(0) if invoice_match else None,
        "invoice_date": date_match.group(0) if date_match else None,
        "seller_name": seller_name,
        "seller_gstin": gstin_match.group(0) if gstin_match else (explicit_bad_gstin.group(0) if explicit_bad_gstin else None),
        "grand_total": grand_total,
        "subtotal": subtotal,
        "total_tax": tax,
        "total_discount": 0.0,
        "round_off": 0.0,
        "line_items": [],
        "currency": "USD" if "USD" in words else ("EUR" if "EUR" in words else None),
    }


async def _evaluate_one(path: Path) -> EvalResult:
    t0 = time.time()
    annotation = json.loads(path.read_text(encoding="utf-8"))
    words = annotation.get("words") or []
    tags = annotation.get("ner_tags") or []
    doc_id = path.stem.replace("_hugg_train", "").replace("_hugg_test", "").replace("_hugg_dev", "")
    image = _image_for(annotation)
    pdf = _convert_to_pdf(image, doc_id)
    split = path.stem.split("_")[-1]

    fields = _extract_fields(words, tags)
    ctx = _ctx(doc_id)

    supervisor = await supervisor_agent.run(
        ctx,
        doc_type="tax_invoice",
        classifier_confidence=0.92,
        classifier_reason="FATURA invoice benchmark document",
    )
    validation = await validation_agent.run(
        ctx,
        extraction={"doc_type": "tax_invoice", "schema_version": "gst_invoice_v1", "fields": fields},
    )
    findings = [
        {
            "rule_id": f.rule_id,
            "severity": f.severity.value,
            "message": f.message,
            "field": f.field,
            "expected": f.expected,
            "actual": f.actual,
        }
        for f in validation.output
    ]
    overall = 0.45 * 0.86 + 0.20 * 0.90 + 0.15 * 0.88 + 0.20 * validation.confidence
    route = "human_review" if overall < 0.95 or any(f["severity"] == "error" for f in findings) else "json_formatter"

    return EvalResult(
        document_id=doc_id,
        image_path=str(image.relative_to(ROOT)).replace("\\", "/"),
        pdf_path=str(pdf.relative_to(ROOT)).replace("\\", "/"),
        split=split,
        word_count=len(words),
        doc_type="tax_invoice",
        supervisor_specialists=(supervisor.output or {}).get("specialists", []),
        mcp_tools=(validation.raw or {}).get("mcp_tools", []),
        fields=fields,
        findings=findings,
        validation_confidence=validation.confidence,
        overall_confidence=overall,
        route=route,
        latency_ms=int((time.time() - t0) * 1000),
    )


def _write_report(results: list[EvalResult]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    payload = [r.__dict__ for r in results]
    JSON_REPORT.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    total = len(results)
    auto = sum(1 for r in results if r.route == "json_formatter")
    review = total - auto
    avg_conf = sum(r.overall_confidence for r in results) / max(total, 1)
    errors = sum(1 for r in results for f in r.findings if f["severity"] == "error")
    warnings = sum(1 for r in results for f in r.findings if f["severity"] == "warning")

    rows = "\n".join(
        f"""
        <tr>
          <td><img src="../../subset/{r.image_path.split('subset/')[-1]}" alt="{r.document_id}"></td>
          <td><strong>{r.document_id}</strong><br><a href="{r.pdf_path.split('results/')[-1]}">PDF</a></td>
          <td>{r.word_count}</td>
          <td>{r.fields.get('invoice_number') or '<span class="muted">missing</span>'}</td>
          <td>{r.fields.get('seller_gstin') or '<span class="muted">missing</span>'}</td>
          <td>{r.fields.get('grand_total') or '<span class="muted">missing</span>'}</td>
          <td><span class="pill {r.route}">{r.route}</span></td>
          <td>{r.overall_confidence:.2f}</td>
          <td>{len(r.findings)}</td>
        </tr>
        """
        for r in results
    )
    findings = "\n".join(
        f"<li><strong>{r.document_id}</strong>: "
        + ("; ".join(f"{f['severity']}:{f['rule_id']}[{f.get('field') or '-'}]" for f in r.findings) or "no findings")
        + "</li>"
        for r in results
    )
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>FATURA Evaluation Results</title>
  <style>
    body {{ margin: 0; font-family: Arial, sans-serif; background: #f7f8fb; color: #18202f; }}
    header {{ padding: 28px 36px; background: #172033; color: white; }}
    h1 {{ margin: 0 0 8px; font-size: 28px; }}
    main {{ padding: 24px 36px 40px; }}
    .cards {{ display: grid; grid-template-columns: repeat(5, minmax(140px, 1fr)); gap: 12px; margin-bottom: 22px; }}
    .card {{ background: white; border: 1px solid #dde2ea; border-radius: 8px; padding: 16px; }}
    .label {{ color: #667085; font-size: 12px; text-transform: uppercase; letter-spacing: .04em; }}
    .value {{ font-size: 26px; font-weight: 700; margin-top: 6px; }}
    table {{ width: 100%; border-collapse: collapse; background: white; border: 1px solid #dde2ea; border-radius: 8px; overflow: hidden; }}
    th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid #edf0f5; vertical-align: middle; font-size: 14px; }}
    th {{ background: #eef2f7; color: #344054; }}
    img {{ width: 74px; height: 98px; object-fit: cover; border: 1px solid #d0d5dd; }}
    .pill {{ display: inline-block; padding: 4px 8px; border-radius: 999px; font-weight: 700; font-size: 12px; }}
    .json_formatter {{ background: #dcfce7; color: #166534; }}
    .human_review {{ background: #fee2e2; color: #991b1b; }}
    .muted {{ color: #98a2b3; }}
    section {{ margin-top: 24px; }}
    li {{ margin: 7px 0; }}
  </style>
</head>
<body>
  <header>
    <h1>FATURA Invoice Evaluation</h1>
    <div>Open dataset from Zenodo DOI 10.5281/zenodo.8261508. Offline oracle-text evaluation over converted PDF samples.</div>
  </header>
  <main>
    <div class="cards">
      <div class="card"><div class="label">Documents</div><div class="value">{total}</div></div>
      <div class="card"><div class="label">Auto Route</div><div class="value">{auto}</div></div>
      <div class="card"><div class="label">Review Route</div><div class="value">{review}</div></div>
      <div class="card"><div class="label">Avg Confidence</div><div class="value">{avg_conf:.2f}</div></div>
      <div class="card"><div class="label">Findings</div><div class="value">{errors}E / {warnings}W</div></div>
    </div>
    <table>
      <thead><tr><th>Preview</th><th>Document</th><th>Words</th><th>Invoice #</th><th>GSTIN</th><th>Total</th><th>Route</th><th>Confidence</th><th>Findings</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
    <section>
      <h2>Validation Findings</h2>
      <ul>{findings}</ul>
    </section>
  </main>
</body>
</html>"""
    REPORT.write_text(html, encoding="utf-8")


async def main() -> int:
    files = _annotation_files()
    if not files:
        raise SystemExit(f"No annotations found under {SUBSET}")
    results = [await _evaluate_one(path) for path in files]
    _write_report(results)
    print(json.dumps({"documents": len(results), "report": str(REPORT), "json": str(JSON_REPORT)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

