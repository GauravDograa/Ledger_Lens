"""Domain layer — pure entities, value objects, enums. No I/O, no framework imports."""

from .enums import DocType, JobStatus, Severity, FindingSeverity
from .confidence import Confidence

__all__ = [
    "DocType",
    "JobStatus",
    "Severity",
    "FindingSeverity",
    "Confidence",
]
