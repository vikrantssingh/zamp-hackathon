"""
pipeline.py
-----------
The 5-Stage Autonomous Invoice Triage Pipeline.
Combines 3 real AI engineering patterns (Gemini 2.5 Flash Structured Outputs,
Agentic Critic Reflection Loop, and text-embedding-004 Cosine Similarity)
with deterministic Python financial rules.
"""

import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PO_FILE = DATA_DIR / "purchase_orders.json"
HISTORY_FILE = DATA_DIR / "run_history.json"


# ---------------------------------------------------------------------------
# 1. Pydantic Schemas for Gemini 2.5 Flash Structured Outputs
# ---------------------------------------------------------------------------

class LineItem(BaseModel):
    description: str = Field(description="Description of the billed item or service.")
    quantity: float = Field(description="Quantity billed.")
    unit_price: float = Field(description="Unit price in invoice currency.")
    amount: float = Field(description="Total line item amount.")


class InvoiceExtraction(BaseModel):
    invoice_no: Optional[str] = Field(
        description="Invoice number/ID. Return null if missing or marked [NOT PROVIDED].",
    )
    vendor_name: Optional[str] = Field(
        description="Legal or trading name of the vendor issuing the invoice."
    )
    po_number: Optional[str] = Field(
        description="Purchase Order (PO) reference number if present. Return null if blank or [BLANK].",
    )
    invoice_date: Optional[str] = Field(
        description="Invoice date in YYYY-MM-DD format if legible."
    )
    line_items: list[LineItem] = Field(
        description="All itemized lines on the invoice."
    )
    subtotal: float = Field(description="Subtotal before tax.")
    tax: float = Field(description="Tax / GST amount.")
    total_amount: float = Field(description="Final stated total amount due.")
    is_scanned: bool = Field(
        description="True if the PDF appears to be a scanned/photographed image rather than clean digital text.",
    )
    confidence_score: float = Field(
        description="Overall extraction confidence from 0.0 to 1.0. Lower (<0.85) for blurry, cut-off, or noisy scans.",
    )
    visual_quality_note: str = Field(
        description="Brief note on document legibility, scan tilt, noise, or missing fields.",
    )


class CriticReflectionResult(BaseModel):
    corrected_extraction: InvoiceExtraction
    critic_finding: str = Field(
        description="What the critic found upon re-inspecting the PDF (e.g. missed fee, OCR misread, or genuine vendor math error)."
    )
    math_error_confirmed: bool = Field(
        description="True if the PDF genuinely has an arithmetic discrepancy that cannot be explained by missed fees or OCR misreads."
    )


# ---------------------------------------------------------------------------
# 2. Local JSON Storage Helpers
# ---------------------------------------------------------------------------

def load_purchase_orders() -> list[dict]:
    with open(PO_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_run_history() -> list[dict]:
    if not HISTORY_FILE.exists():
        return []
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def append_run_history(run_record: dict):
    history = load_run_history()
    history.insert(0, run_record)  # newest first
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)


def review_escalated_run(run_id: str, action: str, note: str = "") -> dict:
    """Apply a human reviewer's APPROVE, REJECT, or ESCALATE override to any run."""
    history = load_run_history()
    action_upper = action.strip().upper()
    if action_upper not in {"APPROVE", "REJECT", "ESCALATE"}:
        raise ValueError("Action must be APPROVE, REJECT, or ESCALATE.")

    for run in history:
        if run.get("run_id") == run_id:
            clean_note = note.strip() or "Manual override via AP Dashboard."
            if action_upper == "APPROVE":
                run["decision"] = "APPROVED (HUMAN)"
                run["decision_label"] = "APPROVED (Human Override)"
                run["summary"] = f"[Human Approved: {clean_note}] {run.get('summary', '')}"
                if run.get("stages") and len(run["stages"]) >= 5:
                    run["stages"][4]["status"] = "PASSED"
                    run["stages"][4]["reasoning"] = f"Human reviewer APPROVED: {clean_note}"
            elif action_upper == "ESCALATE":
                run["decision"] = "ESCALATED (HUMAN REVIEW)"
                run["decision_label"] = "ESCALATED (Human Override)"
                run["summary"] = f"[Human Escalated: {clean_note}] {run.get('summary', '')}"
                if run.get("stages") and len(run["stages"]) >= 5:
                    run["stages"][4]["status"] = "WARNING"
                    run["stages"][4]["reasoning"] = f"Human reviewer ESCALATED: {clean_note}"
            else:
                run["decision"] = "REJECTED"
                run["decision_label"] = "REJECTED (Human Override)"
                run["summary"] = f"[Human Rejected: {clean_note}] {run.get('summary', '')}"
                if run.get("stages") and len(run["stages"]) >= 5:
                    run["stages"][4]["status"] = "FAILED"
                    run["stages"][4]["reasoning"] = f"Human reviewer REJECTED: {clean_note}"

            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(history, f, indent=2)
            return run

    raise ValueError(f"Run {run_id} not found.")


def override_run_decision(run_id: str, decision: str, reason: str = "") -> dict:
    """Apply a human override ('APPROVED' or 'REJECTED') to any run in run_history.json."""
    history = load_run_history()
    decision_upper = decision.strip().upper()
    if decision_upper not in {"APPROVED", "REJECTED"}:
        raise ValueError("Decision must be 'APPROVED' or 'REJECTED'.")

    override_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    clean_reason = reason.strip() or "Manual override via AP Dashboard."

    for run in history:
        if run.get("run_id") == run_id:
            if decision_upper == "APPROVED":
                run["decision"] = "MANUALLY APPROVED"
                run["decision_label"] = "MANUALLY APPROVED"
                stage5_status = "PASSED"
            else:
                run["decision"] = "MANUALLY REJECTED"
                run["decision_label"] = "MANUALLY REJECTED"
                stage5_status = "FAILED"

            run["human_override"] = {
                "decision": run["decision"],
                "reason": clean_reason,
                "timestamp": override_ts,
            }
            run["summary"] = f"[{run['decision']} @ {override_ts}: {clean_reason}] {run.get('summary', '')}"
            if run.get("stages") and len(run["stages"]) >= 5:
                run["stages"][4]["status"] = stage5_status
                run["stages"][4]["reasoning"] = f"{run['decision']}: {clean_reason}"

            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(history, f, indent=2)
            return run

    raise ValueError(f"Run {run_id} not found.")


def _get_genai_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        raise RuntimeError(
            "GEMINI_API_KEY is missing or not configured. Set it in your .env file."
        )
    return genai.Client(api_key=api_key)


def _clean_optional_str(val: Optional[str]) -> Optional[str]:
    if not val:
        return None
    cleaned = val.strip()
    if cleaned.lower() in {"", "null", "none", "n/a", "[blank]", "[not provided]", "not provided", "blank"}:
        return None
    return cleaned


def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    a = np.array(vec_a, dtype=float)
    b = np.array(vec_b, dtype=float)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def _get_embedding(client: genai.Client, text: str) -> tuple[list[float], str]:
    """Generate text embedding using text-embedding-004 (with safe fallback to gemini-embedding-001)."""
    try:
        res = client.models.embed_content(model="text-embedding-004", contents=text)
        return res.embeddings[0].values, "text-embedding-004"
    except Exception as exc:
        if "404" in str(exc) or "not found" in str(exc).lower():
            res = client.models.embed_content(model="gemini-embedding-001", contents=text)
            return res.embeddings[0].values, "gemini-embedding-001"
        raise


def _generate_structured(client: genai.Client, contents: list, schema, temperature: float = 0.1):
    """Call Gemini multimodal structured output with automatic fallback on 503/429/404."""
    models_to_try = [
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.7-flash",
        "gemini-3.8-flash",
        "gemini-3.1-flash-lite",
    ]
    last_err = None
    for model_name in models_to_try:
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=temperature,
                ),
            )
            return resp.parsed, model_name
        except Exception as exc:
            err_str = str(exc)
            if any(code in err_str for code in ("503", "429", "404", "UNAVAILABLE", "NOT_FOUND")):
                last_err = exc
                time.sleep(0.5)
                continue
            raise
    raise last_err


# ---------------------------------------------------------------------------
# 3. The 5-Stage Pipeline Execution Function
# ---------------------------------------------------------------------------

def run_invoice_pipeline(pdf_bytes: bytes, filename: str) -> dict:
    """
    Runs the 5-stage autonomous invoice triage pipeline on a single PDF.
    Returns a structured run record containing stage logs, extracted data,
    final decision, and executive audit summary.
    """
    client = _get_genai_client()
    stages: list[dict] = []

    #Flags that accumulate across stages
    escalate_reasons: list[str] = []
    reject_reasons: list[str] = []
    matched_po_number: Optional[str] = None
    variance_pct: float = 0.0
    decision_suffix: str = ""

    # =========================================================================
    # STAGE 1: AI Multimodal Ingestion & Confidence Check
    # =========================================================================
    t0 = time.perf_counter()
    extraction_prompt = (
        "You are an expert Accounts Payable OCR & Document Intelligence agent. "
        "Inspect this invoice PDF carefully (including if it is a tilted or noisy scanned image). "
        "Extract all fields accurately. If Invoice No or PO Number is blank, missing, or says "
        "'[NOT PROVIDED]' or '[BLANK]', return null for that field. "
        "Provide a realistic confidence_score (0.0 to 1.0): clean digital PDFs should be ~0.97-0.99; "
        "slightly tilted/noisy but legible scans ~0.88-0.94; very blurry or illegible scans <0.85."
    )
    extracted, used_model_s1 = _generate_structured(
        client,
        contents=[
            types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"),
            extraction_prompt,
        ],
        schema=InvoiceExtraction,
        temperature=0.1,
    )
    extracted.invoice_no = _clean_optional_str(extracted.invoice_no)
    extracted.vendor_name = _clean_optional_str(extracted.vendor_name)
    extracted.po_number = _clean_optional_str(extracted.po_number)
    stage1_ms = int((time.perf_counter() - t0) * 1000)

    low_confidence = extracted.confidence_score < 0.85
    if low_confidence:
        escalate_reasons.append(
            f"Low extraction confidence ({extracted.confidence_score:.2f} < 0.85) on scanned document."
        )

    stages.append(
        {
            "stage_name": "AI Multimodal Ingestion & Confidence Check",
            "ai_or_rule_tag": "AI: Gemini 2.5 Flash",
            "status": "WARNING" if low_confidence else "PASSED",
            "latency_ms": stage1_ms,
            "reasoning": (
                f"Extracted invoice for {extracted.vendor_name or 'Unknown Vendor'} "
                f"(confidence: {extracted.confidence_score:.2f}, scanned: {extracted.is_scanned}). "
                f"Visual note: {extracted.visual_quality_note}."
                + (" Below 0.85 threshold -> flagged for human review." if low_confidence else "")
            ),
            "details_json": extracted.model_dump(),
        }
    )

    # =========================================================================
    # STAGE 2: Completeness, Math Sanity & Self-Correction Loop
    # =========================================================================
    t0 = time.perf_counter()
    missing_fields = []
    if not extracted.invoice_no:
        missing_fields.append("invoice_no")
    if not extracted.vendor_name:
        missing_fields.append("vendor_name")
    if extracted.total_amount <= 0:
        missing_fields.append("total_amount")

    math_diff = abs((extracted.subtotal + extracted.tax) - extracted.total_amount)
    line_items_sum = sum(item.amount for item in extracted.line_items)
    line_diff = abs(line_items_sum - extracted.subtotal) if extracted.line_items else 0.0
    math_ok = (math_diff <= 1.0) and (line_diff <= 1.0)

    critic_triggered = False
    critic_finding = None

    if not math_ok:
        # Trigger Agentic Self-Correction (Critic Reflection Loop)
        critic_triggered = True
        critic_prompt = (
            "You are a Financial Audit Critic AI. A first-pass extraction of this invoice failed "
            "the deterministic math check: (subtotal + tax == total_amount) or (sum(line_items) == subtotal).\n"
            f"First-pass extraction:\n{extracted.model_dump_json(indent=2)}\n\n"
            "Re-inspect the PDF image/text carefully. Did the first pass miss a shipping/handling fee, "
            "a discount, or misread a digit? If yes, provide the corrected extraction and set "
            "math_error_confirmed=false. If the PDF itself genuinely states numbers that do not add up, "
            "keep the exact numbers printed on the PDF and set math_error_confirmed=true."
        )
        critic_result, _ = _generate_structured(
            client,
            contents=[
                types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"),
                critic_prompt,
            ],
            schema=CriticReflectionResult,
            temperature=0.0,
        )
        critic_finding = critic_result.critic_finding

        if not critic_result.math_error_confirmed:
            # Check if critic's corrected numbers actually pass deterministic math
            corr = critic_result.corrected_extraction
            corr.invoice_no = _clean_optional_str(corr.invoice_no)
            corr.vendor_name = _clean_optional_str(corr.vendor_name)
            corr.po_number = _clean_optional_str(corr.po_number)
            corr_math_diff = abs((corr.subtotal + corr.tax) - corr.total_amount)
            corr_line_sum = sum(i.amount for i in corr.line_items)
            corr_line_diff = abs(corr_line_sum - corr.subtotal) if corr.line_items else 0.0
            if corr_math_diff <= 1.0 and corr_line_diff <= 1.0:
                extracted = corr
                math_ok = True
                math_diff = corr_math_diff
                line_diff = corr_line_diff

    if missing_fields:
        reject_reasons.append(f"Missing critical invoice fields: {', '.join(missing_fields)}.")
    if not math_ok:
        overcharge = extracted.total_amount - (extracted.subtotal + extracted.tax)
        reject_reasons.append(
            f"Math sanity check failed even after AI Critic re-inspection: "
            f"Subtotal ({extracted.subtotal:,.2f}) + Tax ({extracted.tax:,.2f}) != "
            f"Total ({extracted.total_amount:,.2f}), discrepancy of {overcharge:+,.2f}."
        )

    stage2_ms = int((time.perf_counter() - t0) * 1000)
    if reject_reasons:
        stage2_status = "FAILED"
    elif critic_triggered and math_ok:
        stage2_status = "RETRIED"
    else:
        stage2_status = "PASSED"

    stage2_reasoning_parts = []
    if missing_fields:
        stage2_reasoning_parts.append(f"Missing required fields: {', '.join(missing_fields)}.")
    if critic_triggered:
        stage2_reasoning_parts.append(f"AI Critic triggered: {critic_finding}")
    if math_ok and not missing_fields:
        stage2_reasoning_parts.append(
            f"Math verified: {extracted.subtotal:,.2f} + {extracted.tax:,.2f} = {extracted.total_amount:,.2f}."
        )

    stages.append(
        {
            "stage_name": "Completeness, Math Sanity & Self-Correction Loop",
            "ai_or_rule_tag": "Rule + AI Critic",
            "status": stage2_status,
            "latency_ms": stage2_ms,
            "reasoning": " ".join(stage2_reasoning_parts),
            "details_json": {
                "missing_fields": missing_fields,
                "math_diff": round(math_diff, 2),
                "line_items_diff": round(line_diff, 2),
                "critic_triggered": critic_triggered,
                "critic_finding": critic_finding,
            },
        }
    )

    # =========================================================================
    # STAGE 3: Duplicate Invoice Guard (Deterministic Rule)
    # =========================================================================
    t0 = time.perf_counter()
    history = load_run_history()
    duplicate_run = None

    if extracted.invoice_no and extracted.vendor_name:
        inv_norm = extracted.invoice_no.strip().lower()
        ven_norm = extracted.vendor_name.strip().lower()
        for past in history:
            past_inv = (past.get("invoice_no") or "").strip().lower()
            past_ven = (past.get("vendor_name") or "").strip().lower()
            if past_inv == inv_norm and past_ven == ven_norm and past.get("decision") != "REJECTED":
                duplicate_run = past
                break

    if duplicate_run:
        reject_reasons.append(
            f"Duplicate invoice detected: {extracted.vendor_name} / {extracted.invoice_no} "
            f"matches prior submission '{duplicate_run.get('filename')}' "
            f"(Run {duplicate_run.get('run_id')}, {duplicate_run.get('decision')})."
        )

    prev_ext = Path(duplicate_run.get("filename", "")).suffix.lstrip(".").upper() or "PDF" if duplicate_run else None
    curr_ext = Path(filename).suffix.lstrip(".").upper() or "PDF"

    stage3_ms = int((time.perf_counter() - t0) * 1000)
    stages.append(
        {
            "stage_name": "Duplicate Invoice Guard",
            "ai_or_rule_tag": "Deterministic Rule",
            "status": "FAILED" if duplicate_run else "PASSED",
            "latency_ms": stage3_ms,
            "reasoning": (
                f"Duplicate found! Same Vendor ({extracted.vendor_name}) + Invoice # ({extracted.invoice_no}) "
                f"was already submitted in '{duplicate_run.get('filename')}' ({prev_ext}) on {duplicate_run.get('timestamp')}."
                if duplicate_run
                else (
                    "Skipped duplicate key check (missing invoice_no)."
                    if not extracted.invoice_no
                    else f"No prior non-rejected invoice {extracted.invoice_no} for {extracted.vendor_name}."
                )
            ),
            "details_json": {
                "duplicate_found": bool(duplicate_run),
                "duplicate_rule": "Exact Vendor Name + Invoice Number match (regardless of filename)",
                "matched_run_id": duplicate_run.get("run_id") if duplicate_run else None,
                "previous_submission": (
                    {
                        "run_id": duplicate_run.get("run_id"),
                        "filename": duplicate_run.get("filename"),
                        "file_type": prev_ext,
                        "timestamp": duplicate_run.get("timestamp"),
                        "invoice_no": duplicate_run.get("invoice_no"),
                        "vendor_name": duplicate_run.get("vendor_name"),
                        "amount": duplicate_run.get("amount"),
                        "decision": duplicate_run.get("decision_label") or duplicate_run.get("decision"),
                    }
                    if duplicate_run
                    else None
                ),
                "current_submission": {
                    "filename": filename,
                    "file_type": curr_ext,
                    "invoice_no": extracted.invoice_no,
                    "vendor_name": extracted.vendor_name,
                    "amount": extracted.total_amount,
                },
            },
        }
    )

    # =========================================================================
    # STAGE 4: PO Lookup, Semantic Embedding Match & Tolerance Engine
    # =========================================================================
    t0 = time.perf_counter()
    purchase_orders = load_purchase_orders()
    stage4_details: dict = {}
    stage4_status = "PASSED"
    stage4_reasoning = ""

    if reject_reasons:
        # Even if already rejected in Stage 2/3, log Stage 4 cleanly so all 5 stages are visible
        stage4_status = "WARNING"
        stage4_reasoning = "Skipped PO approval checks because invoice already failed earlier validation."
        stage4_details = {"skipped_due_to_prior_rejection": True}
    else:
        po_record = None
        if extracted.po_number:
            po_norm = extracted.po_number.strip().upper()
            for po in purchase_orders:
                if po["po_number"].upper() == po_norm:
                    po_record = po
                    break

            if not po_record:
                reject_reasons.append(f"Referenced PO '{extracted.po_number}' not found in procurement system.")
                stage4_status = "FAILED"
                stage4_reasoning = f"PO {extracted.po_number} does not exist in purchase_orders.json."
                stage4_details = {"po_lookup": extracted.po_number, "found": False}
            else:
                matched_po_number = po_record["po_number"]
                # Deterministic Split-PO remaining balance calculation
                previously_approved = sum(
                    float(r.get("amount", 0.0))
                    for r in history
                    if r.get("matched_po") == matched_po_number and r.get("decision") == "AUTO-APPROVED"
                )
                po_total = float(po_record["po_total"])
                remaining_balance = po_total - previously_approved

                if remaining_balance <= 0:
                    reject_reasons.append(
                        f"{matched_po_number} has zero remaining balance (PO Total: {po_total:,.2f}, "
                        f"Previously Approved: {previously_approved:,.2f})."
                    )
                    stage4_status = "FAILED"
                    stage4_reasoning = f"{matched_po_number} is already fully exhausted."
                else:
                    variance_pct = ((extracted.total_amount - remaining_balance) / remaining_balance) * 100.0
                    if abs(variance_pct) <= 2.0:
                        if previously_approved > 0 and abs(variance_pct) <= 0.01:
                            decision_suffix = " (Split PO 2/2)"
                            stage4_reasoning = (
                                f"Matched {matched_po_number} (Total: {po_total:,.2f}, Previously Approved: "
                                f"{previously_approved:,.2f}, Remaining: {remaining_balance:,.2f}). "
                                f"Invoice {extracted.total_amount:,.2f} matches remaining balance exactly."
                            )
                        elif abs(variance_pct) > 0.01:
                            decision_suffix = " (Within 2% Tolerance)"
                            stage4_reasoning = (
                                f"Matched {matched_po_number} (Remaining: {remaining_balance:,.2f}). "
                                f"Invoice {extracted.total_amount:,.2f} has {variance_pct:+.2f}% variance "
                                f"(within +-2% auto-approval policy)."
                            )
                        else:
                            stage4_reasoning = (
                                f"Matched {matched_po_number} (Remaining: {remaining_balance:,.2f}). "
                                f"Exact amount match ({extracted.total_amount:,.2f})."
                            )
                        stage4_status = "PASSED"
                    else:
                        escalate_reasons.append(
                            f"Amount {extracted.total_amount:,.2f} exceeds +-2% tolerance against "
                            f"{matched_po_number} remaining balance {remaining_balance:,.2f} ({variance_pct:+.2f}%)."
                        )
                        stage4_status = "WARNING"
                        stage4_reasoning = (
                            f"Variance {variance_pct:+.2f}% exceeds +-2% policy threshold -> escalating for human review."
                        )

                stage4_details = {
                    "match_method": "EXPLICIT_PO",
                    "po_number": matched_po_number,
                    "po_total": po_total,
                    "previously_approved_amount": previously_approved,
                    "remaining_balance": remaining_balance,
                    "invoiced_amount": extracted.total_amount,
                    "variance_pct": round(variance_pct, 2),
                }
        else:
            # PO Number is MISSING -> Semantic Embedding Matcher (text-embedding-004)
            vendor_norm = (extracted.vendor_name or "").strip().lower()
            candidate_pos = [
                po for po in purchase_orders
                if po["status"] == "OPEN" and (
                    vendor_norm in po["vendor_name"].lower() or po["vendor_name"].lower() in vendor_norm
                )
            ]
            if not candidate_pos:
                candidate_pos = [po for po in purchase_orders if po["status"] == "OPEN"]

            invoice_desc = "; ".join(item.description for item in extracted.line_items) or "General vendor services"
            inv_vec, emb_model = _get_embedding(client, invoice_desc)

            scored_candidates = []
            for po in candidate_pos:
                po_vec, _ = _get_embedding(client, po["description"])
                sim = _cosine_similarity(inv_vec, po_vec)
                scored_candidates.append((sim, po))

            scored_candidates.sort(key=lambda x: x[0], reverse=True)
            best_sim, best_po = scored_candidates[0]
            matched_po_number = best_po["po_number"]
            po_total = float(best_po["po_total"])
            variance_pct = ((extracted.total_amount - po_total) / po_total) * 100.0

            escalate_reasons.append(
                f"PO number was missing on invoice. Semantic embedding ({emb_model}) matched "
                f"'{invoice_desc}' to {matched_po_number} ('{best_po['description']}') "
                f"with cosine similarity {best_sim:.2f}. Human confirmation required."
            )
            stage4_status = "WARNING"
            stage4_reasoning = (
                f"PO missing. {emb_model} cosine similarity matched {matched_po_number} "
                f"at {best_sim:.2f} -> escalated for human confirmation."
            )
            stage4_details = {
                "match_method": "SEMANTIC_EMBEDDING",
                "embedding_model": emb_model,
                "invoice_query_text": invoice_desc,
                "matched_po": matched_po_number,
                "matched_po_description": best_po["description"],
                "cosine_similarity": round(best_sim, 4),
                "variance_pct": round(variance_pct, 2),
            }

    stage4_ms = int((time.perf_counter() - t0) * 1000)
    stages.append(
        {
            "stage_name": "PO Lookup, Semantic Embedding Match & Tolerance Engine",
            "ai_or_rule_tag": "Rule + Vector Embeddings",
            "status": stage4_status,
            "latency_ms": stage4_ms,
            "reasoning": stage4_reasoning,
            "details_json": stage4_details,
        }
    )

    # =========================================================================
    # STAGE 5: Final Decision & Executive Audit Summary
    # =========================================================================
    t0 = time.perf_counter()
    if reject_reasons:
        decision = "REJECTED"
        if duplicate_run:
            decision_label = "REJECTED: Duplicate Invoice"
        else:
            decision_label = "REJECTED"
        summary = " | ".join(reject_reasons)
        stage5_status = "FAILED"
    elif escalate_reasons:
        decision = "ESCALATED (HUMAN REVIEW)"
        decision_label = "ESCALATED (HUMAN REVIEW)"
        summary = " | ".join(escalate_reasons)
        stage5_status = "WARNING"
    else:
        decision = "AUTO-APPROVED"
        decision_label = f"AUTO-APPROVED{decision_suffix}"
        summary = (
            f"Invoice {extracted.invoice_no} from {extracted.vendor_name} for INR {extracted.total_amount:,.2f} "
            f"passed all AI extraction, math sanity, duplicate, and PO tolerance checks against {matched_po_number}."
        )
        stage5_status = "PASSED"

    stage5_ms = int((time.perf_counter() - t0) * 1000)
    stages.append(
        {
            "stage_name": "Final Decision & Executive Audit Summary",
            "ai_or_rule_tag": "Deterministic Rule",
            "status": stage5_status,
            "latency_ms": stage5_ms,
            "reasoning": summary,
            "details_json": {
                "decision": decision,
                "decision_label": decision_label,
                "escalate_reasons": escalate_reasons,
                "reject_reasons": reject_reasons,
            },
        }
    )

    run_record = {
        "run_id": f"run-{uuid.uuid4().hex[:8]}",
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "filename": filename,
        "invoice_no": extracted.invoice_no or "MISSING",
        "vendor_name": extracted.vendor_name or "Unknown",
        "matched_po": matched_po_number or "UNMATCHED",
        "amount": extracted.total_amount,
        "variance_pct": round(variance_pct, 2),
        "decision": decision,
        "decision_label": decision_label,
        "summary": summary,
        "stages": stages,
    }

    append_run_history(run_record)
    return run_record
