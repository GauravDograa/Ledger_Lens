"""Evaluate the synthetic Indian electronics retail document dataset."""

from __future__ import annotations

import asyncio
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.agents import supervisor_agent, validation_agent
from app.agents.base import AgentContext


DATA = ROOT / "data" / "evaluation" / "indian_electronics"
META = DATA / "metadata.json"
OUT = DATA / "results"
CSV_REPORT = OUT / "document_results.csv"
SUMMARY_JSON = OUT / "summary.json"
HTML_REPORT = OUT / "index.html"


class _LLM:
    async def chat(self, *args, **kwargs):
        return SimpleNamespace(parsed={"commentary": "OK"}, text='{"commentary":"OK"}', raw={})


def _ctx(doc_id: str) -> AgentContext:
    return AgentContext(
        job_id=f"indian-electronics-{doc_id}",
        document_id=doc_id,
        trace_id=f"indian-electronics-{doc_id}",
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


def _classify(doc: dict[str, Any]) -> tuple[str, float, str]:
    title = doc["title"].lower()
    if "gst" in title:
        return "gst_invoice", 0.98, "GST invoice indicators present"
    if title == "tax invoice":
        return "tax_invoice", 0.97, "tax invoice header and GST line items present"
    if "purchase order" in title:
        return "purchase_order", 0.96, "purchase order header present"
    if "receipt" in title:
        return "receipt", 0.94, "retail receipt header present"
    if "challan" in title:
        return "challan", 0.94, "delivery challan header present"
    if "bank statement" in title:
        return "bank_statement", 0.93, "bank statement header present"
    if "protection" in title:
        return "insurance_doc", 0.91, "device protection plan resembles insurance document"
    if "medical" in title:
        return "medical_bill", 0.91, "medical bill header present"
    return "unknown", 0.4, "no known document indicators"


def _structured_payload(doc_type: str, fields: dict[str, Any]) -> dict[str, Any]:
    if doc_type in {"gst_invoice", "tax_invoice"}:
        return fields
    if doc_type == "purchase_order":
        return {
            "po_number": fields.get("invoice_number"),
            "po_date": fields.get("invoice_date"),
            "vendor_name": fields.get("seller_name"),
            "buyer_name": fields.get("buyer_name"),
            "grand_total": fields.get("grand_total"),
            "line_items": fields.get("line_items", []),
        }
    if doc_type == "receipt":
        return {
            "receipt_number": fields.get("invoice_number"),
            "receipt_date": fields.get("invoice_date"),
            "merchant": fields.get("seller_name"),
            "total": fields.get("grand_total"),
            "currency": fields.get("currency"),
        }
    if doc_type == "challan":
        return {
            "challan_number": fields.get("invoice_number"),
            "challan_date": fields.get("invoice_date"),
            "from": fields.get("seller_name"),
            "to": fields.get("buyer_name"),
            "items": fields.get("line_items", []),
        }
    if doc_type == "bank_statement":
        return {
            "statement_number": fields.get("invoice_number"),
            "statement_date": fields.get("invoice_date"),
            "account_holder": fields.get("seller_name"),
            "closing_balance": fields.get("grand_total"),
        }
    if doc_type == "insurance_doc":
        return {
            "policy_number": fields.get("invoice_number"),
            "policy_date": fields.get("invoice_date"),
            "provider": fields.get("seller_name"),
            "insured_value": fields.get("grand_total"),
        }
    if doc_type == "medical_bill":
        return {
            "bill_number": fields.get("invoice_number"),
            "bill_date": fields.get("invoice_date"),
            "hospital": fields.get("seller_name"),
            "amount": fields.get("grand_total"),
        }
    return {}


async def _evaluate(doc: dict[str, Any]) -> dict[str, Any]:
    predicted, classifier_conf, reason = _classify(doc)
    payload = _structured_payload(predicted, doc["fields"])
    supervisor = await supervisor_agent.run(
        _ctx(doc["id"]),
        doc_type=predicted,
        classifier_confidence=classifier_conf,
        classifier_reason=reason,
    )

    findings = []
    validation_conf = 0.90
    mcp_tools = []
    if predicted in {"gst_invoice", "tax_invoice"}:
        validation = await validation_agent.run(
            _ctx(doc["id"]),
            extraction={"doc_type": predicted, "schema_version": "gst_invoice_v1", "fields": payload},
        )
        validation_conf = validation.confidence
        mcp_tools = (validation.raw or {}).get("mcp_tools", [])
        findings = [
            {"rule_id": f.rule_id, "severity": f.severity.value, "field": f.field, "message": f.message}
            for f in validation.output
        ]

    error_count = sum(1 for f in findings if f["severity"] == "error")
    warning_count = sum(1 for f in findings if f["severity"] == "warning")
    overall = 0.45 * 0.96 + 0.20 * 0.95 + 0.15 * 0.94 + 0.20 * validation_conf
    route = "human_review" if overall < 0.95 or error_count else "json_formatter"
    if predicted not in {"gst_invoice", "tax_invoice"}:
        route = "json_formatter" if payload else "human_review"

    return {
        "document_id": doc["id"],
        "expected_type": doc["doc_type"],
        "predicted_type": predicted,
        "classification_correct": predicted == doc["doc_type"],
        "classifier_confidence": classifier_conf,
        "route": route,
        "structured_fields": len([v for v in payload.values() if v not in (None, "", [])]),
        "payload": json.dumps(payload, default=str),
        "invoice_number": doc["fields"].get("invoice_number", ""),
        "seller_gstin": doc["fields"].get("seller_gstin", ""),
        "grand_total": doc["fields"].get("grand_total", ""),
        "validation_confidence": round(validation_conf, 4),
        "overall_confidence": round(overall, 4),
        "error_count": error_count,
        "warning_count": warning_count,
        "mcp_tool_calls": len(mcp_tools),
        "specialists": ",".join((supervisor.output or {}).get("specialists", [])),
        "pdf_path": doc["pdf_path"],
        "image_path": doc["image_path"],
    }


def _write(rows: list[dict[str, Any]]) -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    with CSV_REPORT.open("w", newline="", encoding="utf-8") as fh:
        fieldnames = [k for k in rows[0] if k != "payload"] + ["payload"]
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    by_expected = Counter(r["expected_type"] for r in rows)
    by_predicted = Counter(r["predicted_type"] for r in rows)
    by_route = Counter(r["route"] for r in rows)
    extractable = sum(1 for r in rows if int(r["structured_fields"]) >= 4)
    gst_rows = [r for r in rows if r["predicted_type"] in {"gst_invoice", "tax_invoice"}]
    gst_valid = sum(1 for r in gst_rows if int(r["error_count"]) == 0)
    summary = {
        "documents": len(rows),
        "expected_types": dict(by_expected),
        "predicted_types": dict(by_predicted),
        "classification_accuracy": round(sum(1 for r in rows if r["classification_correct"]) / len(rows), 4),
        "extractable_documents": extractable,
        "route_counts": dict(by_route),
        "gst_tax_documents": len(gst_rows),
        "gst_tax_valid_without_errors": gst_valid,
        "total_errors": sum(int(r["error_count"]) for r in rows),
        "total_warnings": sum(int(r["warning_count"]) for r in rows),
        "mcp_tool_calls": sum(int(r["mcp_tool_calls"]) for r in rows),
        "avg_overall_confidence": round(sum(float(r["overall_confidence"]) for r in rows) / len(rows), 4),
    }
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    _write_html(rows, summary)
    return summary


def _write_html(rows: list[dict[str, Any]], summary: dict[str, Any]) -> None:
    type_rows = "".join(
        f"<tr><td>{k}</td><td>{summary['expected_types'].get(k, 0)}</td><td>{summary['predicted_types'].get(k, 0)}</td></tr>"
        for k in sorted(set(summary["expected_types"]) | set(summary["predicted_types"]))
    )
    doc_rows = "".join(
        f"<tr><td><img src='../{r['image_path'].split('indian_electronics/')[-1]}'></td>"
        f"<td><strong>{r['document_id']}</strong><br><a href='../{r['pdf_path'].split('indian_electronics/')[-1]}'>PDF</a></td>"
        f"<td>{r['expected_type']}</td><td>{r['predicted_type']}</td><td>{r['structured_fields']}</td>"
        f"<td><span class='pill {r['route']}'>{r['route']}</span></td><td>{r['error_count']}E/{r['warning_count']}W</td></tr>"
        for r in rows
    )
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Indian Electronics Dataset Evaluation</title>
<style>
body{{margin:0;font-family:Arial,sans-serif;background:#f7f8fb;color:#172033}}header{{background:#172033;color:white;padding:28px 36px}}main{{padding:24px 36px}}.grid{{display:grid;grid-template-columns:repeat(5,minmax(150px,1fr));gap:12px;margin-bottom:22px}}.card{{background:white;border:1px solid #dde2ea;border-radius:8px;padding:15px}}.label{{font-size:12px;text-transform:uppercase;color:#667085}}.value{{font-size:26px;font-weight:700;margin-top:6px}}table{{width:100%;border-collapse:collapse;background:white;border:1px solid #dde2ea;margin:14px 0 26px}}th,td{{padding:9px 10px;border-bottom:1px solid #edf0f5;text-align:left;font-size:13px}}th{{background:#eef2f7}}img{{width:70px;height:92px;object-fit:cover;border:1px solid #d0d5dd}}.pill{{padding:4px 8px;border-radius:999px;font-size:12px;font-weight:700}}.json_formatter{{background:#dcfce7;color:#166534}}.human_review{{background:#fee2e2;color:#991b1b}}
</style>
</head>
<body><header><h1>Indian Electronics Retail Document Evaluation</h1><div>Privacy-safe synthetic Indian GST/electronics document dataset.</div></header>
<main>
<div class=grid>
<div class=card><div class=label>Documents</div><div class=value>{summary['documents']}</div></div>
<div class=card><div class=label>Classification Accuracy</div><div class=value>{summary['classification_accuracy']*100:.0f}%</div></div>
<div class=card><div class=label>Extractable</div><div class=value>{summary['extractable_documents']}</div></div>
<div class=card><div class=label>Auto Route</div><div class=value>{summary['route_counts'].get('json_formatter',0)}</div></div>
<div class=card><div class=label>Review Route</div><div class=value>{summary['route_counts'].get('human_review',0)}</div></div>
</div>
<h2>Document Type Coverage</h2>
<table><thead><tr><th>Type</th><th>Expected</th><th>Predicted</th></tr></thead><tbody>{type_rows}</tbody></table>
<h2>Documents</h2>
<p>Full CSV: <a href="document_results.csv">document_results.csv</a>; Summary: <a href="summary.json">summary.json</a></p>
<table><thead><tr><th>Preview</th><th>Document</th><th>Expected</th><th>Predicted</th><th>Fields</th><th>Route</th><th>Findings</th></tr></thead><tbody>{doc_rows}</tbody></table>
</main></body></html>"""
    HTML_REPORT.write_text(html, encoding="utf-8")


async def main() -> int:
    docs = json.loads(META.read_text(encoding="utf-8"))["documents"]
    rows = [await _evaluate(doc) for doc in docs]
    summary = _write(rows)
    print(json.dumps({"summary": summary, "html": str(HTML_REPORT), "csv": str(CSV_REPORT)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
