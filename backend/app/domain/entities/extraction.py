"""Extraction entities — Pydantic-based schemas for structured output."""

from __future__ import annotations

from datetime import date
from typing import Optional, Union

from pydantic import BaseModel, Field, ConfigDict


class GSTLineItem(BaseModel):
    """A single line on a GST invoice."""

    model_config = ConfigDict(extra="allow", str_strip_whitespace=True)

    sl_no: Optional[int] = None
    description: str
    hsn_sac: Optional[str] = None
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    discount: Optional[float] = None
    taxable_value: Optional[float] = None
    cgst_rate: Optional[float] = None
    cgst_amount: Optional[float] = None
    sgst_rate: Optional[float] = None
    sgst_amount: Optional[float] = None
    igst_rate: Optional[float] = None
    igst_amount: Optional[float] = None
    total: Optional[float] = None


class GSTInvoiceExtraction(BaseModel):
    """Canonical structured extraction for a GST invoice."""

    model_config = ConfigDict(extra="allow", str_strip_whitespace=True)

    invoice_number: Optional[str] = None
    invoice_date: Optional[Union[date, str]] = None
    seller_name: Optional[str] = None
    seller_gstin: Optional[str] = None
    seller_address: Optional[str] = None
    buyer_name: Optional[str] = None
    buyer_gstin: Optional[str] = None
    buyer_address: Optional[str] = None
    place_of_supply: Optional[str] = None
    line_items: list[GSTLineItem] = Field(default_factory=list)
    subtotal: Optional[float] = None
    total_discount: Optional[float] = None
    total_tax: Optional[float] = None
    cgst_total: Optional[float] = None
    sgst_total: Optional[float] = None
    igst_total: Optional[float] = None
    round_off: Optional[float] = None
    grand_total: Optional[float] = None
    amount_in_words: Optional[str] = None
    currency: Optional[str] = "INR"
    irn: Optional[str] = None
    ack_number: Optional[str] = None
    ack_date: Optional[Union[date, str]] = None


# A union of all supported extraction schemas. In Phase 1 only GST is wired.
ExtractionFields = Union[GSTInvoiceExtraction, dict]
