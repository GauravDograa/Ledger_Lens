"""Validation finding — one rule outcome from the validation agent."""

from __future__ import annotations

from dataclasses import dataclass, field as dc_field
from typing import Any, Optional

from ..enums import Severity


@dataclass
class ValidationFinding:
    rule_id: str
    severity: Severity
    message: str
    field: Optional[str] = None
    expected: Any = None
    actual: Any = None
    details: dict = dc_field(default_factory=dict)

