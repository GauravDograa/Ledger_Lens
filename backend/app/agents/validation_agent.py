"""Validation agent — deterministic Python rules + LLM commentary on borderline cases.

Returns a list of ValidationFinding (rule_id, severity, message, field, expected, actual).
"""

from __future__ import annotations

import json
import logging
from typing import Any

from app.agents.base import AgentContext, AgentResult
from app.application.ports.llm import LLMMessage, LLMRole
from app.domain.entities.validation import ValidationFinding
from app.domain.enums import Severity
from app.infrastructure.mcp import EnterpriseMCPTools

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------- rules --

def _f(d: dict, path: list[str], default=None):
    cur: Any = d
    for p in path:
        if not isinstance(cur, dict) or p not in cur:
            return default
        cur = cur[p]
    return cur


def _round2(x: float | None) -> float | None:
    if x is None:
        return None
    return round(float(x) + 1e-9, 2)


def _check_required_present(d: dict) -> list[ValidationFinding]:
    required = [
        ("invoice_number", "string"),
        ("invoice_date", "string"),
        ("seller_name", "string"),
        ("seller_gstin", "string"),
        ("grand_total", "number"),
    ]
    out: list[ValidationFinding] = []
    for field, _t in required:
        v = d.get(field)
        if v in (None, "", []):
            out.append(
                ValidationFinding(
                    rule_id="required_field_missing",
                    severity=Severity.ERROR,
                    message=f"required field '{field}' is missing",
                    field=field,
                    expected="non-empty value",
                    actual=v,
                )
            )
    return out


def _check_gstin_format(d: dict) -> list[ValidationFinding]:
    """Indian GSTIN: 15 chars, 2 digits + 5 letters + 4 digits + 1 letter + 1 alnum + 'Z' + 1 alnum."""
    import re

    pat = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$")
    out: list[ValidationFinding] = []
    for f in ("seller_gstin", "buyer_gstin"):
        v = d.get(f)
        if v and not pat.match(str(v).strip()):
            out.append(
                ValidationFinding(
                    rule_id="gstin_format_invalid",
                    severity=Severity.ERROR,
                    message=f"{f} '{v}' is not a valid 15-char GSTIN",
                    field=f,
                    expected="^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$",
                    actual=v,
                )
            )
    return out


def _check_line_totals(d: dict) -> list[ValidationFinding]:
    """Per-line: taxable_value + tax_amounts == line total (within ₹0.05)."""
    out: list[ValidationFinding] = []
    items = d.get("line_items") or []
    for idx, li in enumerate(items):
        if not isinstance(li, dict):
            continue
        try:
            taxable = float(li.get("taxable_value") or 0.0)
            cgst = float(li.get("cgst_amount") or 0.0)
            sgst = float(li.get("sgst_amount") or 0.0)
            igst = float(li.get("igst_amount") or 0.0)
            disc = float(li.get("discount") or 0.0)
        except (TypeError, ValueError):
            continue
        expected_total = taxable + cgst + sgst + igst - disc
        actual = li.get("total")
        if actual is None:
            continue
        try:
            actual_f = float(actual)
        except (TypeError, ValueError):
            continue
        if abs(expected_total - actual_f) > 0.05:
            out.append(
                ValidationFinding(
                    rule_id="line_total_mismatch",
                    severity=Severity.WARNING,
                    message=f"line #{idx+1} total {actual_f:.2f} != taxable+c gst+s gst+igst-discount {expected_total:.2f}",
                    field=f"line_items[{idx}].total",
                    expected=round(expected_total, 2),
                    actual=actual_f,
                )
            )
    return out


def _check_grand_total(d: dict) -> list[ValidationFinding]:
    out: list[ValidationFinding] = []
    try:
        subtotal = float(d.get("subtotal") or 0.0)
        tax = float(d.get("total_tax") or 0.0)
        disc = float(d.get("total_discount") or 0.0)
        r_off = float(d.get("round_off") or 0.0)
    except (TypeError, ValueError):
        return out
    expected = subtotal + tax - disc + r_off
    actual = d.get("grand_total")
    if actual is None:
        return out
    try:
        actual_f = float(actual)
    except (TypeError, ValueError):
        return out
    if abs(expected - actual_f) > 0.10:
        out.append(
            ValidationFinding(
                rule_id="grand_total_mismatch",
                severity=Severity.ERROR,
                message=f"grand_total {actual_f:.2f} != subtotal+tax-discount+round_off {expected:.2f}",
                field="grand_total",
                expected=round(expected, 2),
                actual=actual_f,
            )
        )
    return out


def _check_tax_split(d: dict) -> list[ValidationFinding]:
    """CGST+SGST+IGST should equal total_tax."""
    out: list[ValidationFinding] = []
    try:
        cgst = float(d.get("cgst_total") or 0.0)
        sgst = float(d.get("sgst_total") or 0.0)
        igst = float(d.get("igst_total") or 0.0)
        tax = float(d.get("total_tax") or 0.0)
    except (TypeError, ValueError):
        return out
    if tax <= 0:
        return out
    if abs(cgst + sgst + igst - tax) > 0.05:
        out.append(
            ValidationFinding(
                rule_id="tax_split_mismatch",
                severity=Severity.WARNING,
                message=f"CGST+SGST+IGST ({cgst+sgst+igst:.2f}) != total_tax ({tax:.2f})",
                field="total_tax",
                expected=round(tax, 2),
                actual=round(cgst + sgst + igst, 2),
            )
        )
    # If inter-state, should be IGST only (no CGST/SGST)
    if igst > 0 and (cgst > 0 or sgst > 0):
        out.append(
            ValidationFinding(
                rule_id="igst_cgst_sgst_coexist",
                severity=Severity.WARNING,
                message="invoice has both IGST and CGST/SGST; expected one or the other",
                field="tax",
            )
        )
    return out


def _deterministic_findings(payload: dict) -> list[ValidationFinding]:
    out: list[ValidationFinding] = []
    out += _check_required_present(payload)
    out += _check_gstin_format(payload)
    out += _check_line_totals(payload)
    out += _check_grand_total(payload)
    out += _check_tax_split(payload)
    return out


async def _mcp_findings(payload: dict) -> tuple[list[ValidationFinding], list[dict]]:
    tools = EnterpriseMCPTools()
    out: list[ValidationFinding] = []
    results: list[dict] = []

    seller_gstin = payload.get("seller_gstin")
    seller_name = payload.get("seller_name")
    invoice_number = payload.get("invoice_number")
    grand_total = payload.get("grand_total")

    gstin_result = await tools.lookup_gstin(seller_gstin)
    results.append(gstin_result)
    if gstin_result.get("status") == "invalid_format":
        out.append(
            ValidationFinding(
                rule_id="mcp_gstin_lookup_failed",
                severity=Severity.ERROR,
                message="MCP GSTIN lookup rejected seller_gstin format",
                field="seller_gstin",
                expected="active GSTIN record",
                actual=seller_gstin,
                details=gstin_result,
            )
        )

    vendor_result = await tools.lookup_vendor(gstin=seller_gstin, name=seller_name)
    results.append(vendor_result)
    if vendor_result.get("ok") and float(vendor_result.get("match_confidence") or 0.0) < 0.70:
        out.append(
            ValidationFinding(
                rule_id="mcp_vendor_low_confidence",
                severity=Severity.WARNING,
                message="Vendor database returned a low-confidence match",
                field="seller_name",
                expected="vendor master match >= 0.70",
                actual=vendor_result.get("match_confidence"),
                details=vendor_result,
            )
        )

    erp_result = await tools.check_invoice_duplicate(
        invoice_number=invoice_number,
        seller_gstin=seller_gstin,
        grand_total=grand_total,
    )
    results.append(erp_result)
    if erp_result.get("status") == "duplicate_found":
        out.append(
            ValidationFinding(
                rule_id="mcp_erp_duplicate_invoice",
                severity=Severity.ERROR,
                message="ERP duplicate check found an existing invoice",
                field="invoice_number",
                expected="no existing invoice",
                actual=invoice_number,
                details=erp_result,
            )
        )
    return out, results
# --------------------------------------------------------------------- LLM commentary --

COMMENTARY_PROMPT = """You are a finance reviewer. Given the extracted GST invoice below and
the deterministic findings, add a short natural-language commentary ONLY for borderline cases.
If everything looks fine, return {{"commentary": "OK"}}.
Do NOT add new findings; the rules above are authoritative.

Deterministic findings:
{findings}

Extracted payload (truncated):
{payload}
"""


async def _llm_commentary(ctx: AgentContext, payload: dict, findings: list[ValidationFinding]) -> str:
    settings = ctx.settings
    sys_msg = LLMMessage(role=LLMRole.SYSTEM, content="You are concise. JSON only.")
    summary = [
        {
            "rule_id": f.rule_id,
            "severity": f.severity.value,
            "message": f.message,
        }
        for f in findings
    ]
    user_msg = LLMMessage(
        role=LLMRole.USER,
        content=COMMENTARY_PROMPT.format(
            findings=json.dumps(summary, indent=2),
            payload=json.dumps(payload, indent=2, default=str)[:3000],
        ),
    )
    try:
        resp = await ctx.llm.chat(
            [sys_msg, user_msg],
            model=settings.ollama_text_model,
            temperature=0.0,
            json_mode=True,
        )
        if resp.parsed and isinstance(resp.parsed, dict):
            return str(resp.parsed.get("commentary", "")).strip()
        return resp.text.strip()
    except Exception as e:
        logger.warning("commentary llm failed: %s", e)
        return ""


# --------------------------------------------------------------------- entry point --

async def run(ctx: AgentContext, extraction: dict) -> AgentResult[list[ValidationFinding]]:
    payload = extraction.get("fields") if isinstance(extraction, dict) else {}
    if not isinstance(payload, dict):
        payload = {}

    findings = _deterministic_findings(payload)
    mcp_findings, mcp_results = await _mcp_findings(payload)
    findings.extend(mcp_findings)

    # If no blocking errors, ask the LLM for optional commentary (non-blocking).
    if not any(f.severity is Severity.ERROR for f in findings):
        commentary = await _llm_commentary(ctx, payload, findings)
        if commentary and commentary.upper() != "OK":
            findings.append(
                ValidationFinding(
                    rule_id="llm_commentary",
                    severity=Severity.INFO,
                    message=commentary[:1000],
                )
            )

    # Confidence: 0.95 baseline, -0.05 per failing rule (cap 0.0).
    n_fail = sum(1 for f in findings if f.severity in (Severity.WARNING, Severity.ERROR))
    confidence = max(0.0, 0.95 - 0.05 * n_fail)
    return AgentResult(
        output=findings,
        confidence=confidence,
        notes=f"{len(findings)} findings ({sum(1 for f in findings if f.severity is Severity.ERROR)} errors)",
        raw={
            "rules_run": ["required", "gstin_format", "line_totals", "grand_total", "tax_split"],
            "mcp_tools": mcp_results,
        },
    )



