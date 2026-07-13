"""Generate a privacy-safe Indian electronics retail document dataset.

The generated corpus contains realistic GST invoices plus related retail
documents from electronics stores: tax invoices, receipts, purchase orders,
delivery challans, bank statements, warranty/insurance documents, and medical
bills as negative/adjacent classes supported by the classifier.
"""

from __future__ import annotations

import json
import random
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "evaluation" / "indian_electronics"
PDF_DIR = OUT / "pdfs"
IMG_DIR = OUT / "images"
META = OUT / "metadata.json"


random.seed(20260713)

STORES = [
    ("Croma Digital Retail Pvt Ltd", "27AAACC1234F1Z5", "Mumbai, Maharashtra", "27"),
    ("Reliance Digital Electronics", "29AABCR1718E1ZQ", "Bengaluru, Karnataka", "29"),
    ("Vijay Sales Appliances LLP", "07AAAFV0123H1Z2", "New Delhi, Delhi", "07"),
    ("Sangeetha Mobiles Pvt Ltd", "33AABCS4321K1Z8", "Chennai, Tamil Nadu", "33"),
    ("Poorvika Mobiles Retail Ltd", "33AAECP9876G1Z4", "Coimbatore, Tamil Nadu", "33"),
]

BUYERS = [
    ("Aarav Sharma", "29ABCDE1234F1Z5", "Bengaluru, KA"),
    ("Neha Verma", "27XYZAB9876C1Z4", "Pune, MH"),
    ("TechNova Solutions Pvt Ltd", "07AACCT4444M1Z9", "Noida, UP"),
    ("BluePeak Systems LLP", "33AABFB7654N1Z1", "Chennai, TN"),
]

ITEMS = [
    ("Smartphone 5G 128GB", "85171300", 18, 24999),
    ("Laptop i5 16GB 512GB", "84713010", 18, 64990),
    ("Bluetooth Earbuds", "85183000", 18, 2999),
    ("LED TV 43 inch", "85287217", 18, 32990),
    ("Wireless Router AX1800", "85176290", 18, 4999),
    ("External SSD 1TB", "85235100", 18, 7999),
    ("Smart Watch AMOLED", "91021200", 18, 9999),
    ("USB-C Fast Charger", "85044030", 18, 1499),
]


def _font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _valid_invoice_no(prefix: str, i: int) -> str:
    return f"{prefix}-{date.today().year % 100}-{i:05d}"


def _money(v: float) -> float:
    return round(v + 1e-9, 2)


def _invoice_fields(doc_type: str, i: int) -> dict[str, Any]:
    seller = random.choice(STORES)
    buyer = random.choice(BUYERS)
    state_same = seller[3] == buyer[1][:2]
    chosen = random.sample(ITEMS, random.randint(1, 4))
    line_items = []
    subtotal = 0.0
    cgst_total = sgst_total = igst_total = 0.0
    for idx, item in enumerate(chosen, start=1):
        qty = random.randint(1, 3)
        taxable = _money(item[3] * qty)
        tax_amount = _money(taxable * item[2] / 100)
        if state_same:
            cgst = sgst = _money(tax_amount / 2)
            igst = 0.0
        else:
            cgst = sgst = 0.0
            igst = tax_amount
        line_total = _money(taxable + cgst + sgst + igst)
        subtotal = _money(subtotal + taxable)
        cgst_total = _money(cgst_total + cgst)
        sgst_total = _money(sgst_total + sgst)
        igst_total = _money(igst_total + igst)
        line_items.append(
            {
                "sl_no": idx,
                "description": item[0],
                "hsn_sac": item[1],
                "quantity": qty,
                "unit_price": item[3],
                "discount": 0.0,
                "taxable_value": taxable,
                "cgst_rate": 9.0 if state_same else 0.0,
                "cgst_amount": cgst,
                "sgst_rate": 9.0 if state_same else 0.0,
                "sgst_amount": sgst,
                "igst_rate": 0.0 if state_same else 18.0,
                "igst_amount": igst,
                "total": line_total,
            }
        )
    total_tax = _money(cgst_total + sgst_total + igst_total)
    grand_total = _money(subtotal + total_tax)
    inv_date = date(2026, 7, 1) + timedelta(days=i % 20)
    return {
        "invoice_number": _valid_invoice_no("INV" if doc_type != "purchase_order" else "PO", i),
        "invoice_date": inv_date.isoformat(),
        "seller_name": seller[0],
        "seller_gstin": seller[1],
        "seller_address": seller[2],
        "buyer_name": buyer[0],
        "buyer_gstin": buyer[1],
        "buyer_address": buyer[2],
        "place_of_supply": buyer[2],
        "line_items": line_items,
        "subtotal": subtotal,
        "total_discount": 0.0,
        "total_tax": total_tax,
        "cgst_total": cgst_total,
        "sgst_total": sgst_total,
        "igst_total": igst_total,
        "round_off": 0.0,
        "grand_total": grand_total,
        "currency": "INR",
    }


def _render_doc(doc: dict[str, Any]) -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (1240, 1754), "white")
    draw = ImageDraw.Draw(img)
    f_title = _font(42, True)
    f_h = _font(26, True)
    f = _font(22)
    small = _font(18)

    color = "#172033"
    draw.rectangle([0, 0, 1240, 120], fill=color)
    draw.text((50, 36), doc["title"], fill="white", font=f_title)
    y = 155
    fields = doc["fields"]
    draw.text((50, y), fields.get("seller_name", doc["seller"]), fill="black", font=f_h)
    y += 35
    for line in [
        fields.get("seller_address", "Electronics Retail Store, India"),
        f"GSTIN: {fields.get('seller_gstin', 'N/A')}",
        f"Document No: {fields.get('invoice_number', doc['id'])}",
        f"Date: {fields.get('invoice_date', '2026-07-13')}",
    ]:
        draw.text((50, y), line, fill="black", font=f)
        y += 30
    y += 20
    draw.text((50, y), "Bill To / Party", fill="black", font=f_h)
    y += 35
    for line in [
        fields.get("buyer_name", "Walk-in Customer"),
        fields.get("buyer_address", "India"),
        f"GSTIN: {fields.get('buyer_gstin', 'URP')}",
    ]:
        draw.text((50, y), line, fill="black", font=f)
        y += 28
    y += 30
    headers = ["Item", "HSN", "Qty", "Taxable", "Tax", "Total"]
    xs = [50, 500, 650, 740, 900, 1030]
    draw.rectangle([45, y - 8, 1195, y + 32], fill="#eef2f7")
    for x, h in zip(xs, headers):
        draw.text((x, y), h, fill="black", font=small)
    y += 46
    for li in fields.get("line_items", [])[:8]:
        vals = [
            li["description"],
            li["hsn_sac"],
            str(li["quantity"]),
            f"{li['taxable_value']:.2f}",
            f"{li['cgst_amount'] + li['sgst_amount'] + li['igst_amount']:.2f}",
            f"{li['total']:.2f}",
        ]
        for x, val in zip(xs, vals):
            draw.text((x, y), val[:32], fill="black", font=small)
        y += 32
    y += 25
    for label, value in [
        ("Subtotal", fields.get("subtotal")),
        ("CGST", fields.get("cgst_total")),
        ("SGST", fields.get("sgst_total")),
        ("IGST", fields.get("igst_total")),
        ("Grand Total", fields.get("grand_total")),
    ]:
        if value is not None:
            draw.text((860, y), label, fill="black", font=f)
            draw.text((1060, y), f"INR {float(value):.2f}", fill="black", font=f)
            y += 32
    draw.text((50, 1660), "Generated synthetic dataset for privacy-safe document AI evaluation.", fill="#667085", font=small)
    image_path = IMG_DIR / f"{doc['id']}.jpg"
    pdf_path = PDF_DIR / f"{doc['id']}.pdf"
    img.save(image_path, quality=92)
    img.save(pdf_path, "PDF", resolution=150.0)
    doc["image_path"] = str(image_path.relative_to(ROOT)).replace("\\", "/")
    doc["pdf_path"] = str(pdf_path.relative_to(ROOT)).replace("\\", "/")


def _make_doc(doc_type: str, i: int) -> dict[str, Any]:
    fields = _invoice_fields(doc_type, i)
    titles = {
        "gst_invoice": "GST TAX INVOICE",
        "tax_invoice": "TAX INVOICE",
        "purchase_order": "PURCHASE ORDER",
        "receipt": "RETAIL RECEIPT",
        "challan": "DELIVERY CHALLAN",
        "bank_statement": "BANK STATEMENT",
        "insurance_doc": "DEVICE PROTECTION PLAN",
        "medical_bill": "MEDICAL BILL",
    }
    if doc_type in {"receipt", "challan", "purchase_order"}:
        fields["seller_gstin"] = fields["seller_gstin"] if doc_type != "receipt" else None
    if doc_type in {"bank_statement", "insurance_doc", "medical_bill"}:
        fields = {
            "invoice_number": _valid_invoice_no(doc_type[:3].upper(), i),
            "invoice_date": fields["invoice_date"],
            "seller_name": fields["seller_name"],
            "grand_total": fields["grand_total"],
            "currency": "INR",
            "line_items": fields["line_items"][:2],
        }
    return {
        "id": f"{doc_type}_{i:03d}",
        "doc_type": doc_type,
        "title": titles[doc_type],
        "seller": fields.get("seller_name", "Indian Electronics Retailer"),
        "fields": fields,
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    counts = {
        "gst_invoice": 24,
        "tax_invoice": 20,
        "purchase_order": 12,
        "receipt": 10,
        "challan": 8,
        "bank_statement": 4,
        "insurance_doc": 4,
        "medical_bill": 3,
    }
    docs: list[dict[str, Any]] = []
    idx = 1
    for doc_type, count in counts.items():
        for _ in range(count):
            doc = _make_doc(doc_type, idx)
            _render_doc(doc)
            docs.append(doc)
            idx += 1
    META.write_text(json.dumps({"documents": docs}, indent=2), encoding="utf-8")
    print(json.dumps({"documents": len(docs), "metadata": str(META), "pdf_dir": str(PDF_DIR)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
