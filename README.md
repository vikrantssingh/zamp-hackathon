# Zamp AP — Autonomous Invoice Triage (PS-1)

An end-to-end, live-runnable Accounts Payable (AP) invoice triage system built for **PS-1: Invoice Processing — from PDF to Decision**.

It combines **3 real AI engineering patterns** (`gemini-3.5-flash` structured multimodal extraction, an agentic Critic reflection loop, and `text-embedding-004` / `gemini-embedding-001` semantic PO matching) with **deterministic Python financial rules**, a **4-state progressive React + Tailwind UI**, and a **Human-in-the-Loop Override** workflow.

---

## Quick Start (Local Development)

### 0. Configure your Gemini API Key
Copy `.env.example` to `.env` in the project root and add your key:
```bash
cp .env.example .env
# Edit .env and set GEMINI_API_KEY=your_actual_key
```

### 1. Start the Backend (Terminal 1)
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
*(On startup, `generate_samples.py` automatically seeds `backend/data/purchase_orders.json`, `backend/data/run_history.json`, and generates the 5 sample PDFs in `backend/sample_invoices/`.)*

### 2. Start the Frontend (Terminal 2)
```bash
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173** in your browser.

---

## Cloud Deployment (Render + Vercel)

- **Backend (Render.com):** Uses [render.yaml](render.yaml) (`Root Directory: backend`, `Start Command: uvicorn main:app --host 0.0.0.0 --port $PORT`, Env Var: `GEMINI_API_KEY`).
- **Frontend (Vercel.com):** Uses [frontend/vercel.json](frontend/vercel.json) (`Root Directory: frontend`, Framework: `Vite`, Env Var: `VITE_API_URL=https://your-render-backend.onrender.com`).

---

## Plain-English Walkthrough (For 5-Minute Loom & Live Interview)

### Codebase Structure
- **`backend/generate_samples.py`** — Generates 5 realistic invoice PDFs (including a tilted/noisy phone-scanned image PDF) and seeds `purchase_orders.json` + `run_history.json`.
- **`backend/pipeline.py`** — The core 5-stage pipeline (`run_invoice_pipeline`) plus `override_run_decision`. Every stage logs its name, `AI` vs `RULE` tag, status (`PASSED`, `WARNING`, `FAILED`, `RETRIED`), latency in ms, human-readable reasoning, and raw JSON details.
- **`backend/main.py`** — FastAPI server exposing `/api/samples`, `/api/process-sample/{filename}`, `/api/process-upload`, `/api/history`, `/api/runs/{run_id}/override`, and `/api/reset`.
- **`frontend/src/App.jsx` + `components/`** — Progressive 4-state UI:
  1. **Initial Landing:** Clean upload dropzone + 5 Quick Demo Sample pills.
  2. **Ready to Run:** Selected File Card with filename, file size, slide-over **View PDF** drawer, and **▶ Run Pipeline**.
  3. **Live Execution:** Sequential 5-stage animated tracker.
  4. **Final Decision + Human Override:** Executive audit summary + **Force Approve / Force Reject** with Override Reason saved to `run_history.json`, plus a dedicated **Run History** tab.

### The 3 AI Engineering Patterns (Paired with Deterministic Rules)
1. **Multimodal Structured Extraction + Confidence-Based Routing (`Stage 1`)**
   - Uses Gemini Flash with Pydantic Structured Outputs (`InvoiceExtraction`) directly on raw PDF bytes—handling both clean digital PDFs and tilted/noisy phone-scanned images.
   - Extracts a field-level `confidence_score` (`0.0` to `1.0`). If `confidence_score < 0.85`, the invoice is routed to `ESCALATED (HUMAN REVIEW)` even if the numbers look fine.
2. **Agentic Self-Correction / Critic Reflection Loop (`Stage 2`)**
   - Deterministic Python checks `abs((subtotal + tax) - total_amount) <= 1.0`.
   - If math fails on the first pass, we do **not** immediately reject. We trigger a **second targeted Gemini Vision Critic call** (`CriticReflectionResult`) asking it to re-inspect the PDF for missed shipping/handling fees, discounts, or OCR digit misreads. If the corrected extraction passes math, the pipeline recovers (`RETRIED`); otherwise it rejects as a genuine vendor billing error.
3. **Embedding-Based Semantic PO Matcher (`Stage 4`)**
   - When `po_number` is blank on an invoice, we embed the invoice's line-item descriptions and the vendor's open PO descriptions (`text-embedding-004` / `gemini-embedding-001`) and compute NumPy cosine similarity.
   - Surfaces the exact similarity score and escalates to `ESCALATED (HUMAN REVIEW)` for human confirmation.
4. **Deterministic Financial Rules (`Stages 3 & 4`)**
   - **Duplicate Guard:** Exact `vendor_name + invoice_no` check against `run_history.json` regardless of filename, showing a side-by-side Previous vs Current submission comparison.
   - **Split-PO & Tolerance Engine:** Computes `remaining_balance = po_total - previously_approved_amount` and enforces a strict `±2%` auto-approval tolerance.

---

## The 5 Prepared Demo Scenarios
1. **`01_Happy_Path_ApexCloud.pdf`** — Clean PDF for `PO-8801` (INR 1,00,000 exact match) → **`AUTO-APPROVED`**. *(Run it a second time to demonstrate **`REJECTED: Duplicate Invoice`**!)*
2. **`02_Edge_SplitPO_TechNova.pdf`** — Partial Invoice #2 (INR 80,000) for `PO-8802` (INR 2,00,000 total, with INR 1,20,000 pre-seeded in `run_history.json`) → **`AUTO-APPROVED (Split PO 2/2)`**.
3. **`03_Edge_Scanned_Tolerance_BharatSteel.pdf`** — Tilted, noisy phone-scanned PDF for `PO-8803` (INR 50,750 vs INR 50,000 = `+1.5%` variance) → **`AUTO-APPROVED (Within 2% Tolerance)`**.
4. **`04_Edge_MissingPO_SemanticMatch_MetroLogistics.pdf`** — Blank PO number; embeddings match line items to `PO-8804` → **`ESCALATED (HUMAN REVIEW)`**.
5. **`05_Edge_Corrupt_MissingID_MathError.pdf`** — Missing Invoice # and INR 6,000 overcharge (`50,000 + 9,000 = 59,000` vs stated `65,000`); triggers AI Critic re-inspection → **`REJECTED`**.
