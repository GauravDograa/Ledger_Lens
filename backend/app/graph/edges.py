"""Conditional edges."""

from __future__ import annotations

from typing import Literal

from app.settings import get_settings


def route_after_validation(state: dict) -> Literal["human_review", "json_formatter"]:
    s = get_settings()
    overall = float(state.get("overall_confidence") or 0.0)
    findings = state.get("findings") or []
    has_error = any((f or {}).get("severity") == "error" for f in findings)
    if overall < s.auto_approve_threshold or has_error:
        return "human_review"
    return "json_formatter"
