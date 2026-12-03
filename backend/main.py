"""
main.py
-------
FastAPI server for Zamp AP — Autonomous Invoice Triage.
Exposes endpoints to list/preview sample PDFs, process uploaded or sample
invoices through the 5-stage AI pipeline, view run history, and reset demo data.
"""

from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from generate_samples import (
    SAMPLES_DIR,
    ensure_all_seed_assets,
    seed_data_files,
)
from pipeline import (
    load_purchase_orders,
    load_run_history,
    override_run_decision,
    review_escalated_run,
    run_invoice_pipeline,
)

# Load .env from project root (zamp/.env) or backend/.env
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")
load_dotenv(Path(__file__).resolve().parent / ".env")

SAMPLE_METADATA = [
    {
        "filename": "01_Happy_Path_ApexCloud.pdf",
        "title": "01 · Happy Path (Apex Cloud)",
        "badge": "AUTO-APPROVED",
        "badge_color": "emerald",
        "description": "Clean PDF for PO-8801 (INR 1,00,000 exact match, confidence 0.99).",
    },
    {
        "filename": "02_Edge_SplitPO_TechNova.pdf",
        "title": "02 · Split PO 2/2 (TechNova)",
        "badge": "SPLIT PO",
        "badge_color": "blue",
        "description": "Partial Invoice #2 (INR 80,000) matching remaining balance of PO-8802.",
    },
    {
        "filename": "03_Edge_Scanned_Tolerance_BharatSteel.pdf",
        "title": "03 · Scanned +1.5% Tolerance",
        "badge": "SCAN + TOLERANCE",
        "badge_color": "amber",
        "description": "Tilted, noisy phone-scanned PDF for PO-8803 (INR 50,750 = +1.5% variance).",
    },
    {
        "filename": "04_Edge_MissingPO_SemanticMatch_MetroLogistics.pdf",
        "title": "04 · Missing PO (Semantic Match)",
        "badge": "VECTOR MATCH",
        "badge_color": "purple",
        "description": "Blank PO number; matched to PO-8804 via text-embedding-004 cosine similarity.",
    },
    {
        "filename": "05_Edge_Corrupt_MissingID_MathError.pdf",
        "title": "05 · Missing ID + Math Error",
        "badge": "AI CRITIC REJECT",
        "badge_color": "rose",
        "description": "Missing Invoice # and INR 6,000 overcharge; triggers AI Critic reflection loop.",
    },
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_all_seed_assets()
    yield


app = FastAPI(title="Zamp AP — Autonomous Invoice Triage", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _compute_stats(history: list[dict]) -> dict:
    total = len(history)
    auto_approved = sum(
        1
        for r in history
        if r.get("decision") in ("AUTO-APPROVED", "APPROVED (HUMAN)", "MANUALLY APPROVED")
    )
    escalated = sum(1 for r in history if "ESCALATED" in (r.get("decision") or ""))
    rejected = sum(
        1 for r in history if r.get("decision") in ("REJECTED", "MANUALLY REJECTED")
    )
    auto_pct = round((auto_approved / total) * 100, 1) if total > 0 else 0.0
    return {
        "total_runs": total,
        "auto_approved_count": auto_approved,
        "auto_approved_pct": auto_pct,
        "escalated_count": escalated,
        "rejected_count": rejected,
    }


@app.get("/api/health")
def health_check():
    return {"status": "ok"}


@app.get("/api/samples")
def list_samples():
    enriched = []
    for item in SAMPLE_METADATA:
        pdf_path = SAMPLES_DIR / item["filename"]
        size_bytes = pdf_path.stat().st_size if pdf_path.exists() else 0
        enriched.append({**item, "size_bytes": size_bytes})
    return enriched


@app.get("/api/samples/{filename}")
def get_sample_pdf(filename: str):
    pdf_path = SAMPLES_DIR / Path(filename).name
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="Sample PDF not found.")
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{pdf_path.name}"'},
    )


@app.post("/api/process-sample/{filename}")
def process_sample(filename: str):
    pdf_path = SAMPLES_DIR / Path(filename).name
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="Sample PDF not found.")
    pdf_bytes = pdf_path.read_bytes()
    try:
        return run_invoice_pipeline(pdf_bytes, pdf_path.name)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/process-upload")
async def process_upload(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="Uploaded PDF is empty.")
    try:
        return run_invoice_pipeline(pdf_bytes, file.filename)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/history")
def get_history():
    history = load_run_history()
    return {
        "stats": _compute_stats(history),
        "runs": history,
    }


@app.get("/api/purchase-orders")
def get_purchase_orders():
    return load_purchase_orders()


class ReviewRequest(BaseModel):
    action: str
    note: str = ""


@app.post("/api/runs/{run_id}/review")
def review_run(run_id: str, body: ReviewRequest):
    try:
        updated_run = review_escalated_run(run_id, body.action, body.note)
        history = load_run_history()
        return {
            "run": updated_run,
            "stats": _compute_stats(history),
            "runs": history,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


class OverrideRequest(BaseModel):
    decision: str
    reason: str = ""


@app.post("/api/runs/{run_id}/override")
def override_run(run_id: str, body: OverrideRequest):
    try:
        updated_run = override_run_decision(run_id, body.decision, body.reason)
        history = load_run_history()
        return {
            "run": updated_run,
            "stats": _compute_stats(history),
            "runs": history,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/reset")
def reset_demo_data():
    seed_data_files(force_reset=True)
    history = load_run_history()
    return {
        "message": "Demo data reset to initial state.",
        "stats": _compute_stats(history),
        "runs": history,
    }
