"""
generate_samples.py
-------------------
Creates initial seed JSON files (purchase_orders.json, run_history.json)
and generates 5 realistic sample invoice PDFs in backend/sample_invoices/
for 1-click live demo testing.
"""

import json
import os
import random
from pathlib import Path
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SAMPLES_DIR = BASE_DIR / "sample_invoices"

PO_FILE = DATA_DIR / "purchase_orders.json"
HISTORY_FILE = DATA_DIR / "run_history.json"


INITIAL_PURCHASE_ORDERS = [
    {
        "po_number": "PO-8801",
        "vendor_name": "Apex Cloud Services",
        "description": "Enterprise Cloud Hosting & Managed Kubernetes Cluster (Q4 Annual Plan)",
        "po_total": 100000.0,
        "currency": "INR",
        "status": "OPEN",
        "department": "Engineering Infrastructure",
    },
    {
        "po_number": "PO-8802",
        "vendor_name": "TechNova Supplies",
        "description": "Workstation Laptops, Docking Stations & Ergonomic Monitors Batch",
        "po_total": 200000.0,
        "currency": "INR",
        "status": "OPEN",
        "department": "IT Procurement",
    },
    {
        "po_number": "PO-8803",
        "vendor_name": "Bharat Steel Works",
        "description": "Galvanized Structural Steel Beams & Fastener Assemblies",
        "po_total": 50000.0,
        "currency": "INR",
        "status": "OPEN",
        "department": "Facilities & Operations",
    },
    {
        "po_number": "PO-8804",
        "vendor_name": "Metro Logistics",
        "description": "Warehouse Racking & Storage Units",
        "po_total": 75000.0,
        "currency": "INR",
        "status": "OPEN",
        "department": "Supply Chain",
    },
]


INITIAL_RUN_HISTORY = [
    {
        "run_id": "run-seed-001",
        "timestamp": "2026-12-01T09:30:00Z",
        "filename": "TechNova_Partial_Invoice_1.pdf",
        "invoice_no": "INV-TN-2026-001",
        "vendor_name": "TechNova Supplies",
        "matched_po": "PO-8802",
        "amount": 120000.0,
        "variance_pct": 0.0,
        "decision": "AUTO-APPROVED",
        "decision_label": "AUTO-APPROVED (Split PO 1/2)",
        "summary": "Pre-approved partial invoice #1 for PO-8802 (INR 1,20,000 of INR 2,00,000). Remaining PO balance: INR 80,000.",
        "stages": [
            {
                "stage_name": "AI Multimodal Ingestion & Confidence Check",
                "ai_or_rule_tag": "AI: Gemini 2.5 Flash",
                "status": "PASSED",
                "latency_ms": 1120,
                "reasoning": "Clean digital PDF parsed with 0.99 confidence.",
                "details_json": {"confidence_score": 0.99, "is_scanned": False},
            },
            {
                "stage_name": "Completeness, Math Sanity & Self-Correction Loop",
                "ai_or_rule_tag": "Rule + AI Critic",
                "status": "PASSED",
                "latency_ms": 4,
                "reasoning": "All required fields present; subtotal (102,000) + tax (18,000) == total (120,000).",
                "details_json": {"math_diff": 0.0, "critic_triggered": False},
            },
            {
                "stage_name": "Duplicate Invoice Guard",
                "ai_or_rule_tag": "Deterministic Rule",
                "status": "PASSED",
                "latency_ms": 2,
                "reasoning": "No prior invoice INV-TN-2026-001 found for TechNova Supplies.",
                "details_json": {"duplicate_found": False},
            },
            {
                "stage_name": "PO Lookup, Semantic Embedding Match & Tolerance Engine",
                "ai_or_rule_tag": "Rule + Vector Embeddings",
                "status": "PASSED",
                "latency_ms": 6,
                "reasoning": "Matched PO-8802 (Total: 200,000). Partial invoice 120,000 leaves 80,000 remaining.",
                "details_json": {"po_number": "PO-8802", "remaining_balance_after": 80000.0},
            },
            {
                "stage_name": "Final Decision & Executive Audit Summary",
                "ai_or_rule_tag": "Deterministic Rule",
                "status": "PASSED",
                "latency_ms": 2,
                "reasoning": "Auto-approved as Split PO 1/2.",
                "details_json": {"decision": "AUTO-APPROVED"},
            },
        ],
    }
]


def _draw_clean_invoice_pdf(
    output_path: Path,
    vendor_name: str,
    vendor_address: str,
    invoice_no: str,
    invoice_date: str,
    po_number: str,
    line_items: list[dict],
    subtotal: float,
    tax: float,
    total_amount: float,
    note: str = "",
):
    """Helper to render a clean, realistic corporate invoice PDF using fpdf2."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Header bar
    pdf.set_fill_color(24, 34, 56)
    pdf.rect(0, 0, 210, 32, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_xy(14, 9)
    pdf.cell(120, 8, vendor_name)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(14, 18)
    pdf.cell(120, 6, vendor_address)

    pdf.set_font("Helvetica", "B", 16)
    pdf.set_xy(145, 11)
    pdf.cell(50, 8, "TAX INVOICE", align="R")

    # Reset text color
    pdf.set_text_color(30, 41, 59)

    # Bill To & Invoice Metadata
    pdf.set_xy(14, 42)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(90, 6, "BILL TO:")
    pdf.set_xy(14, 48)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(90, 5, "Zamp Operations Pvt. Ltd.")
    pdf.set_xy(14, 53)
    pdf.cell(90, 5, "Accounts Payable Department")
    pdf.set_xy(14, 58)
    pdf.cell(90, 5, "Bengaluru, KA 560001")

    # Right metadata box
    pdf.set_fill_color(241, 245, 249)
    pdf.rect(120, 40, 76, 28, style="F")
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_xy(124, 43)
    pdf.cell(32, 6, "Invoice No:")
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(36, 6, invoice_no if invoice_no else "[NOT PROVIDED]", align="R")

    pdf.set_font("Helvetica", "B", 9)
    pdf.set_xy(124, 50)
    pdf.cell(32, 6, "Invoice Date:")
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(36, 6, invoice_date, align="R")

    pdf.set_font("Helvetica", "B", 9)
    pdf.set_xy(124, 57)
    pdf.cell(32, 6, "PO Number:")
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(36, 6, po_number if po_number else "[BLANK]", align="R")

    # Line items table header
    y = 80
    pdf.set_fill_color(226, 232, 240)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_xy(14, y)
    pdf.cell(96, 8, "  Description", border=1, fill=True)
    pdf.cell(20, 8, "Qty", border=1, align="C", fill=True)
    pdf.cell(32, 8, "Unit Price", border=1, align="R", fill=True)
    pdf.cell(34, 8, "Amount (INR)", border=1, align="R", fill=True)

    # Line items rows
    pdf.set_font("Helvetica", "", 9)
    y += 8
    for item in line_items:
        pdf.set_xy(14, y)
        pdf.cell(96, 9, f"  {item['description']}", border=1)
        pdf.cell(20, 9, str(item["quantity"]), border=1, align="C")
        pdf.cell(32, 9, f"{item['unit_price']:,.2f}", border=1, align="R")
        pdf.cell(34, 9, f"{item['amount']:,.2f}", border=1, align="R")
        y += 9

    # Totals block
    y += 8
    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(120, y)
    pdf.cell(40, 7, "Subtotal:", align="R")
    pdf.cell(36, 7, f"INR {subtotal:,.2f}", align="R")

    y += 7
    pdf.set_xy(120, y)
    pdf.cell(40, 7, "GST / Tax (18%):", align="R")
    pdf.cell(36, 7, f"INR {tax:,.2f}", align="R")

    y += 9
    pdf.set_fill_color(24, 34, 56)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_xy(120, y)
    pdf.cell(40, 9, "Total Amount:", align="R", fill=True)
    pdf.cell(36, 9, f"INR {total_amount:,.2f}", align="R", fill=True)

    pdf.set_text_color(71, 85, 105)
    if note:
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_xy(14, y + 18)
        pdf.multi_cell(182, 5, f"Notes: {note}")

    pdf.output(str(output_path))


def _draw_scanned_invoice_pdf(output_path: Path):
    """
    Creates Scenario 3: a simulated tilted, slightly noisy phone-scanned
    image PDF for Bharat Steel Works (PO-8803, INR 50,750 = +1.5% tolerance).
    """
    width, height = 1240, 1754
    img = Image.new("RGB", (width, height), (244, 241, 234))  # off-white paper
    draw = ImageDraw.Draw(img)

    try:
        font_lg = ImageFont.truetype("arial.ttf", 38)
        font_md = ImageFont.truetype("arial.ttf", 26)
        font_sm = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font_lg = ImageFont.load_default()
        font_md = ImageFont.load_default()
        font_sm = ImageFont.load_default()

    # Header
    draw.rectangle([60, 60, 1180, 175], fill=(32, 42, 60))
    draw.text((90, 90), "BHARAT STEEL WORKS", fill=(255, 255, 255), font=font_lg)
    draw.text((90, 136), "Industrial Estate, Pune 411019", fill=(210, 220, 235), font=font_sm)
    draw.text((910, 100), "INVOICE", fill=(255, 255, 255), font=font_lg)

    # Metadata
    draw.text((80, 230), "Bill To: Zamp Operations Pvt. Ltd.", fill=(25, 25, 25), font=font_md)
    draw.text((80, 270), "Accounts Payable, Bengaluru", fill=(55, 55, 55), font=font_sm)

    draw.rectangle([740, 220, 1160, 360], outline=(80, 80, 80), width=2)
    draw.text((760, 235), "Invoice No:  INV-BS-2026-309", fill=(20, 20, 20), font=font_sm)
    draw.text((760, 275), "Date:        2026-11-28", fill=(20, 20, 20), font=font_sm)
    draw.text((760, 315), "PO Number:   PO-8803", fill=(20, 20, 20), font=font_sm)

    # Table
    draw.rectangle([80, 430, 1160, 485], fill=(220, 224, 230), outline=(60, 60, 60))
    draw.text((100, 445), "Description", fill=(20, 20, 20), font=font_md)
    draw.text((700, 445), "Qty", fill=(20, 20, 20), font=font_md)
    draw.text((830, 445), "Rate", fill=(20, 20, 20), font=font_md)
    draw.text((1000, 445), "Amount", fill=(20, 20, 20), font=font_md)

    draw.rectangle([80, 485, 1160, 560], outline=(60, 60, 60))
    draw.text((100, 510), "Galvanized Structural Steel Beams", fill=(25, 25, 25), font=font_sm)
    draw.text((705, 510), "20", fill=(25, 25, 25), font=font_sm)
    draw.text((820, 510), "1,750.00", fill=(25, 25, 25), font=font_sm)
    draw.text((995, 510), "35,000.00", fill=(25, 25, 25), font=font_sm)

    draw.rectangle([80, 560, 1160, 635], outline=(60, 60, 60))
    draw.text((100, 585), "Heavy-Duty Fastener Assemblies", fill=(25, 25, 25), font=font_sm)
    draw.text((705, 585), "40", fill=(25, 25, 25), font=font_sm)
    draw.text((820, 585), "200.00", fill=(25, 25, 25), font=font_sm)
    draw.text((1005, 585), "8,000.00", fill=(25, 25, 25), font=font_sm)

    # Totals
    draw.text((760, 700), "Subtotal:", fill=(30, 30, 30), font=font_md)
    draw.text((970, 700), "INR 43,000.00", fill=(30, 30, 30), font=font_md)
    draw.text((760, 745), "Tax (GST):", fill=(30, 30, 30), font=font_md)
    draw.text((985, 745), "INR 7,750.00", fill=(30, 30, 30), font=font_md)
    draw.line([(750, 790), (1160, 790)], fill=(30, 30, 30), width=3)
    draw.text((760, 810), "Total Due:", fill=(10, 10, 10), font=font_lg)
    draw.text((945, 810), "INR 50,750.00", fill=(10, 10, 10), font=font_lg)

    draw.text(
        (80, 920),
        "Note: Slight steel weight surcharge (+1.5%) per dispatch weighbridge slip.",
        fill=(70, 70, 70),
        font=font_sm,
    )

    # Add realistic phone-scan noise and slight tilt
    random.seed(42)
    pixels = img.load()
    for _ in range(18000):
        rx = random.randint(0, width - 1)
        ry = random.randint(0, height - 1)
        delta = random.randint(-28, 28)
        r, g, b = pixels[rx, ry]
        pixels[rx, ry] = (
            max(0, min(255, r + delta)),
            max(0, min(255, g + delta)),
            max(0, min(255, b + delta)),
        )

    img = img.rotate(1.6, expand=False, fillcolor=(235, 232, 224))
    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))

    temp_img_path = SAMPLES_DIR / "_temp_scan.jpg"
    img.save(temp_img_path, format="JPEG", quality=82)

    pdf = FPDF()
    pdf.add_page()
    pdf.image(str(temp_img_path), x=0, y=0, w=210, h=297)
    pdf.output(str(output_path))
    temp_img_path.unlink(missing_ok=True)


def seed_data_files(force_reset: bool = False):
    """Create or reset purchase_orders.json and run_history.json."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if force_reset or not PO_FILE.exists():
        with open(PO_FILE, "w", encoding="utf-8") as f:
            json.dump(INITIAL_PURCHASE_ORDERS, f, indent=2)

    if force_reset or not HISTORY_FILE.exists():
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(INITIAL_RUN_HISTORY, f, indent=2)


def generate_sample_pdfs(force: bool = False):
    """Generate the 5 demo sample PDFs if they do not exist yet."""
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

    p1 = SAMPLES_DIR / "01_Happy_Path_ApexCloud.pdf"
    if force or not p1.exists():
        _draw_clean_invoice_pdf(
            output_path=p1,
            vendor_name="Apex Cloud Services",
            vendor_address="CyberHub Tower B, Gurugram 122002",
            invoice_no="INV-AC-2026-101",
            invoice_date="2026-11-25",
            po_number="PO-8801",
            line_items=[
                {
                    "description": "Enterprise Cloud Hosting & Managed Kubernetes (Q4)",
                    "quantity": 1,
                    "unit_price": 85000.0,
                    "amount": 85000.0,
                }
            ],
            subtotal=85000.0,
            tax=15000.0,
            total_amount=100000.0,
            note="Standard Net-30 payment terms. Thank you for your business.",
        )

    p2 = SAMPLES_DIR / "02_Edge_SplitPO_TechNova.pdf"
    if force or not p2.exists():
        _draw_clean_invoice_pdf(
            output_path=p2,
            vendor_name="TechNova Supplies",
            vendor_address="Electronic City Phase 1, Bengaluru 560100",
            invoice_no="INV-TN-2026-002",
            invoice_date="2026-11-27",
            po_number="PO-8802",
            line_items=[
                {
                    "description": "Ergonomic 27-inch 4K Monitors (Batch 2/2)",
                    "quantity": 4,
                    "unit_price": 17000.0,
                    "amount": 68000.0,
                }
            ],
            subtotal=68000.0,
            tax=12000.0,
            total_amount=80000.0,
            note="Partial Invoice #2 of 2 against PO-8802 (Invoice #1 INV-TN-2026-001 was INR 1,20,000).",
        )

    p3 = SAMPLES_DIR / "03_Edge_Scanned_Tolerance_BharatSteel.pdf"
    if force or not p3.exists():
        _draw_scanned_invoice_pdf(p3)

    p4 = SAMPLES_DIR / "04_Edge_MissingPO_SemanticMatch_MetroLogistics.pdf"
    if force or not p4.exists():
        _draw_clean_invoice_pdf(
            output_path=p4,
            vendor_name="Metro Logistics",
            vendor_address="Bhiwandi Logistics Park, Mumbai 421302",
            invoice_no="INV-ML-2026-412",
            invoice_date="2026-11-29",
            po_number="",  # Intentionally blank to trigger semantic embedding matcher
            line_items=[
                {
                    "description": "Industrial Heavy-Duty Steel Pallet Racks (2000kg)",
                    "quantity": 5,
                    "unit_price": 10000.0,
                    "amount": 50000.0,
                },
                {
                    "description": "Warehouse Shelving Uprights & Crossbars",
                    "quantity": 10,
                    "unit_price": 1500.0,
                    "amount": 15000.0,
                },
            ],
            subtotal=65000.0,
            tax=10000.0,
            total_amount=75000.0,
            note="PO reference omitted by vendor billing team.",
        )

    p5 = SAMPLES_DIR / "05_Edge_Corrupt_MissingID_MathError.pdf"
    if force or not p5.exists():
        _draw_clean_invoice_pdf(
            output_path=p5,
            vendor_name="Apex Cloud Services",
            vendor_address="CyberHub Tower B, Gurugram 122002",
            invoice_no="",  # Missing invoice number
            invoice_date="2026-11-30",
            po_number="PO-8801",
            line_items=[
                {
                    "description": "Dedicated GPU Compute Nodes (Add-on)",
                    "quantity": 2,
                    "unit_price": 25000.0,
                    "amount": 50000.0,
                }
            ],
            subtotal=50000.0,
            tax=9000.0,
            total_amount=65000.0,  # Intentional INR 6,000 overcharge (50k + 9k = 59k != 65k)
            note="Please remit payment immediately.",
        )


def ensure_all_seed_assets():
    """Called on FastAPI startup to guarantee seed JSONs and sample PDFs exist."""
    seed_data_files(force_reset=False)
    generate_sample_pdfs(force=False)


if __name__ == "__main__":
    seed_data_files(force_reset=True)
    generate_sample_pdfs(force=True)
    print("Seed data and 5 sample PDFs generated successfully.")
