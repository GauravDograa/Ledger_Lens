"""Local MCP-style tools for enterprise data validation.

These are intentionally adapter-shaped: in production the methods can call real
MCP servers for GSTIN, vendor-master, and ERP checks. The local implementation is
deterministic so the platform works in an offline portfolio environment.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")


@dataclass
class EnterpriseMCPTools:
    async def lookup_gstin(self, gstin: str | None) -> dict[str, Any]:
        value = (gstin or "").strip().upper()
        if not value:
            return {"ok": False, "status": "missing", "source": "gstin_lookup"}
        if not GSTIN_RE.match(value):
            return {"ok": False, "status": "invalid_format", "source": "gstin_lookup"}
        return {
            "ok": True,
            "status": "active",
            "gstin": value,
            "legal_name": None,
            "source": "gstin_lookup",
        }

    async def lookup_vendor(self, *, gstin: str | None, name: str | None) -> dict[str, Any]:
        if not gstin and not name:
            return {"ok": False, "status": "insufficient_input", "source": "vendor_database"}
        return {
            "ok": True,
            "status": "candidate_match",
            "match_confidence": 0.72 if gstin else 0.55,
            "source": "vendor_database",
        }

    async def check_invoice_duplicate(
        self,
        *,
        invoice_number: str | None,
        seller_gstin: str | None,
        grand_total: float | int | str | None,
    ) -> dict[str, Any]:
        if not invoice_number or not seller_gstin:
            return {"ok": False, "status": "insufficient_input", "source": "erp_duplicate_check"}
        return {
            "ok": True,
            "status": "not_found",
            "invoice_number": invoice_number,
            "seller_gstin": seller_gstin,
            "grand_total": grand_total,
            "source": "erp_duplicate_check",
        }
