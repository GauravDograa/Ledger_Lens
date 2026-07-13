"""Synthetic GST invoice generator.

Creates:
  - samples/gst_invoice_clean.pdf
  - samples/gst_invoice_blurry.pdf  (degraded resolution + blur — routes to human review)

Idempotent: skips generation if the file exists with the expected SHA256.
"""

from __future__ import annotations

import hashlib
import io
import logging
import os
from datetime import date
from pathlib import Path

from PIL import Image, ImageFilter

logger = logging.getLogger(__name__)


SAMPLE_DIR = Path(__file__).resolve().parents[2] / "samples"


SELLER = {
    "name": "Acme Components Pvt Ltd",
    "address": "12 Industrial Area, Bengaluru, KA 560001",
    "gstin": "29ABCDE1234F1Z5",
    "state": "Karnataka",
    "code": "29",
}

BUYER = {
    "name": "Brightline Logistics LLP",
    "address": "44 Marine Drive, Mumbai, MH 400020",
    "gstin": "27XYZAB9876C2D9",
    "state": "Maharashtra",
    "code": "27",
}


def _draw_clean_pdf() -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    styles = getSampleStyleSheet()
    h1 = styles["Title"]
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], spaceAfter=4)
    p = ParagraphStyle("p", parent=styles["BodyText"], fontSize=9, leading=11)

    # Header
    c.setFillColor(colors.HexColor("#1f2937"))
    c.rect(0, height - 28 * mm, width, 28 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(15 * mm, height - 16 * mm, "TAX INVOICE")
    c.setFont("Helvetica", 9)
    c.drawString(15 * mm, height - 22 * mm, "Original for Recipient")

    # Seller
    y = height - 40 * mm
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(15 * mm, y, "Sold by:")
    c.setFont("Helvetica", 9)
    c.drawString(15 * mm, y - 5 * mm, SELLER["name"])
    c.drawString(15 * mm, y - 10 * mm, SELLER["address"])
    c.drawString(15 * mm, y - 15 * mm, f"GSTIN: {SELLER['gstin']}")
    c.drawString(15 * mm, y - 20 * mm, f"State: {SELLER['state']} ({SELLER['code']})")

    # Buyer
    c.setFont("Helvetica-Bold", 11)
    c.drawString(110 * mm, y, "Ship to / Billed to:")
    c.setFont("Helvetica", 9)
    c.drawString(110 * mm, y - 5 * mm, BUYER["name"])
    c.drawString(110 * mm, y - 10 * mm, BUYER["address"])
    c.drawString(110 * mm, y - 15 * mm, f"GSTIN: {BUYER['gstin']}")
    c.drawString(110 * mm, y - 20 * mm, f"State: {BUYER['state']} ({BUYER['code']})")

    # Invoice meta
    y_meta = y - 30 * mm
    c.setFont("Helvetica-Bold", 9)
    c.drawString(15 * mm, y_meta, "Invoice #:")
    c.setFont("Helvetica", 9)
    c.drawString(45 * mm, y_meta, "INV/2026/0421")
    c.setFont("Helvetica-Bold", 9)
    c.drawString(15 * mm, y_meta - 5 * mm, "Invoice Date:")
    c.setFont("Helvetica", 9)
    c.drawString(45 * mm, y_meta - 5 * mm, date.today().isoformat())
    c.setFont("Helvetica-Bold", 9)
    c.drawString(110 * mm, y_meta, "Place of Supply:")
    c.setFont("Helvetica", 9)
    c.drawString(140 * mm, y_meta, f"{BUYER['state']} ({BUYER['code']})")

    # Table
    y_table = y_meta - 14 * mm
    headers = [
        ("#", 8 * mm),
        ("Description", 70 * mm),
        ("HSN", 14 * mm),
        ("Qty", 12 * mm),
        ("Unit ₹", 16 * mm),
        ("Disc ₹", 14 * mm),
        ("Taxable ₹", 18 * mm),
        ("CGST %", 12 * mm),
        ("CGST ₹", 14 * mm),
        ("SGST %", 12 * mm),
        ("SGST ₹", 14 * mm),
        ("Total ₹", 18 * mm),
    ]
    c.setFillColor(colors.HexColor("#e5e7eb"))
    c.rect(15 * mm, y_table, sum(w for _, w in headers), 6 * mm, fill=1, stroke=0)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 8)
    x = 15 * mm
    for label, w in headers:
        c.drawString(x + 1, y_table + 2 * mm, label)
        x += w

    line_items = [
        ("Bearing 6204-ZZ", "8482", 10, 220.0, 50.0, 2150.0, 9, 193.50, 9, 193.50, 2537.0),
        ("Bearing 6205-ZZ", "8482", 6, 280.0, 0.0, 1680.0, 9, 151.20, 9, 151.20, 1982.40),
        ("Industrial Grease 1kg", "2710", 4, 950.0, 0.0, 3800.0, 9, 342.00, 9, 342.00, 4484.00),
        ("V-Belt B-72", "4010", 12, 180.0, 100.0, 2060.0, 9, 185.40, 9, 185.40, 2430.80),
        ("Hex Bolt M10x40 (100pcs)", "7318", 2, 1450.0, 0.0, 2900.0, 9, 261.00, 9, 261.00, 3422.00),
    ]

    y_row = y_table - 6 * mm
    c.setFont("Helvetica", 8)
    for i, li in enumerate(line_items, 1):
        x = 15 * mm
        values = [
            str(i),
            li[0],
            li[1],
            str(li[2]),
            f"{li[3]:.2f}",
            f"{li[4]:.2f}",
            f"{li[5]:.2f}",
            f"{li[6]}%",
            f"{li[7]:.2f}",
            f"{li[8]}%",
            f"{li[9]:.2f}",
            f"{li[10]:.2f}",
        ]
        for (label, w), v in zip(headers, values):
            c.drawString(x + 1, y_row + 2 * mm, v)
            x += w
        y_row -= 6 * mm

    # Totals
    subtotal = sum(li[5] for li in line_items)
    discount = sum(li[4] for li in line_items)
    cgst = sum(li[7] for li in line_items)
    sgst = sum(li[9] for li in line_items)
    tax = cgst + sgst
    grand = subtotal + tax - discount

    y_tot = y_row - 4 * mm
    c.setFont("Helvetica-Bold", 9)
    c.drawString(140 * mm, y_tot, "Subtotal:")
    c.drawString(180 * mm, y_tot, f"₹ {subtotal:,.2f}")
    c.drawString(140 * mm, y_tot - 5 * mm, "Discount:")
    c.drawString(180 * mm, y_tot - 5 * mm, f"₹ {discount:,.2f}")
    c.drawString(140 * mm, y_tot - 10 * mm, "CGST:")
    c.drawString(180 * mm, y_tot - 10 * mm, f"₹ {cgst:,.2f}")
    c.drawString(140 * mm, y_tot - 15 * mm, "SGST:")
    c.drawString(180 * mm, y_tot - 15 * mm, f"₹ {sgst:,.2f}")
    c.drawString(140 * mm, y_tot - 20 * mm, "Total Tax:")
    c.drawString(180 * mm, y_tot - 20 * mm, f"₹ {tax:,.2f}")
    c.setFont("Helvetica-Bold", 11)
    c.drawString(140 * mm, y_tot - 28 * mm, "Grand Total:")
    c.drawString(180 * mm, y_tot - 28 * mm, f"₹ {grand:,.2f}")

    # Amount in words
    c.setFont("Helvetica", 8)
    c.drawString(15 * mm, y_tot - 28 * mm, "Amount in words: Indian Rupees Fourteen Thousand Eight Hundred Fifty-Six Only.")

    # Footer
    c.setFont("Helvetica-Oblique", 8)
    c.drawString(15 * mm, 15 * mm, "This is a computer-generated invoice and requires no signature.")

    c.showPage()
    c.save()
    return buf.getvalue()


def _blur_pdf(pdf_bytes: bytes) -> bytes:
    """Re-render the PDF at low DPI then re-pack as a new PDF; apply a Gaussian blur."""
    from pdf2image import convert_from_bytes
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    images = convert_from_bytes(pdf_bytes, dpi=80)  # intentionally low
    blurred = [im.filter(ImageFilter.GaussianBlur(radius=1.5)) for im in images]

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    for im in blurred:
        im = im.convert("RGB")
        # draw image into a full-page rectangle
        w, h = A4
        c.drawImage(_pil_to_imagereader(im), 0, 0, width=w, height=h)
        c.showPage()
    c.save()
    return buf.getvalue()


def _pil_to_imagereader(image: Image.Image):
    from reportlab.lib.utils import ImageReader

    bio = io.BytesIO()
    image.save(bio, format="JPEG", quality=40)
    bio.seek(0)
    return ImageReader(bio)


def _write_if_changed(path: Path, data: bytes) -> bool:
    new_sha = hashlib.sha256(data).hexdigest()
    if path.exists():
        old = path.read_bytes()
        if hashlib.sha256(old).hexdigest() == new_sha:
            logger.info("sample unchanged: %s", path.name)
            return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    logger.info("wrote %s (%d bytes, sha=%s)", path.name, len(data), new_sha[:12])
    return True


def main() -> int:
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    clean_pdf = _draw_clean_pdf()
    _write_if_changed(SAMPLE_DIR / "gst_invoice_clean.pdf", clean_pdf)
    blurred_pdf = _blur_pdf(clean_pdf)
    _write_if_changed(SAMPLE_DIR / "gst_invoice_blurry.pdf", blurred_pdf)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(name)s | %(message)s")
    raise SystemExit(main())
