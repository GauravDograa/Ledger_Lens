"""Domain enums — DocType, JobStatus, Severity."""

from __future__ import annotations

from enum import Enum


class DocType(str, Enum):
    """Supported document types. The classifier always returns one of these."""

    GST_INVOICE = "gst_invoice"
    TAX_INVOICE = "tax_invoice"
    PURCHASE_ORDER = "purchase_order"
    CHALLAN = "challan"
    RECEIPT = "receipt"
    BANK_STATEMENT = "bank_statement"
    INSURANCE_DOC = "insurance_doc"
    MEDICAL_BILL = "medical_bill"
    UNKNOWN = "unknown"

    @property
    def schema_version(self) -> str:
        """Pinned schema version per document type. Drives JSON formatter output."""
        return {
            DocType.GST_INVOICE: "gst_invoice_v1",
            DocType.TAX_INVOICE: "gst_invoice_v1",  # shares schema family in Phase 1
        }.get(self, f"{self.value}_v1")


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    AWAITING_REVIEW = "awaiting_review"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Severity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


# Convenience alias — findings use this name in JSON responses.
FindingSeverity = Severity
