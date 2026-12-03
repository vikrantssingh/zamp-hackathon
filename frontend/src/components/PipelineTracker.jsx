import React, { useState } from "react";
import {
  CheckCircle2,
  AlertTriangle,
  XCircle,
  RefreshCw,
  ChevronDown,
  ChevronRight,
  Cpu,
  ShieldCheck,
  Loader2,
  ArrowLeft,
  Check,
  X,
} from "lucide-react";

const STAGE_LABELS = [
  { name: "Ingestion & AI OCR", tag: "AI: Gemini Vision" },
  { name: "Completeness & AI Critic", tag: "Rule + AI Critic" },
  { name: "Duplicate Guard", tag: "Deterministic Rule" },
  { name: "PO & Vector Match", tag: "Rule + Embeddings" },
  { name: "Final Decision", tag: "Deterministic Rule" },
];

function StatusBadge({ status }) {
  const map = {
    PASSED: { cls: "bg-emerald-50 text-emerald-700 border-emerald-200", icon: CheckCircle2 },
    WARNING: { cls: "bg-amber-50 text-amber-700 border-amber-200", icon: AlertTriangle },
    FAILED: { cls: "bg-rose-50 text-rose-700 border-rose-200", icon: XCircle },
    RETRIED: { cls: "bg-purple-50 text-purple-700 border-purple-200", icon: RefreshCw },
  };
  const cfg = map[status] || map.PASSED;
  const Icon = cfg.icon;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cfg.cls}`}
    >
      <Icon className="h-3.5 w-3.5" />
      {status}
    </span>
  );
}

function TagBadge({ tag }) {
  const isAI = tag?.toLowerCase().includes("ai") || tag?.toLowerCase().includes("embedding");
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-medium ${
        isAI ? "bg-indigo-50 text-indigo-700" : "bg-slate-100 text-slate-700"
      }`}
    >
      {isAI ? <Cpu className="h-3 w-3" /> : <ShieldCheck className="h-3 w-3" />}
      {tag}
    </span>
  );
}

export default function PipelineTracker({
  currentRun,
  isRunning,
  activeStepIndex,
  error,
  onOverrideRun,
  onResetFlow,
}) {
  const [expandedStages, setExpandedStages] = useState({});
  const [showExtractedJson, setShowExtractedJson] = useState(false);
  const [overrideDecision, setOverrideDecision] = useState("APPROVED");
  const [overrideReason, setOverrideReason] = useState("");
  const [isSavingOverride, setIsSavingOverride] = useState(false);

  const toggleJson = (idx) => {
    setExpandedStages((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  const handleSaveOverride = async () => {
    if (!currentRun || !onOverrideRun) return;
    setIsSavingOverride(true);
    await onOverrideRun(currentRun.run_id, overrideDecision, overrideReason);
    setOverrideReason("");
    setIsSavingOverride(false);
  };

  const decisionBannerStyles = {
    "AUTO-APPROVED": "border-emerald-300 bg-emerald-50 text-emerald-950",
    "MANUALLY APPROVED": "border-emerald-300 bg-emerald-50 text-emerald-950",
    "APPROVED (HUMAN)": "border-emerald-300 bg-emerald-50 text-emerald-950",
    "ESCALATED (HUMAN REVIEW)": "border-amber-300 bg-amber-50 text-amber-950",
    REJECTED: "border-rose-300 bg-rose-50 text-rose-950",
    "MANUALLY REJECTED": "border-rose-300 bg-rose-50 text-rose-950",
  };

  return (
    <div className="mx-auto mt-4 flex max-w-3xl flex-col gap-5">
      {/* Top Back Bar */}
      {!isRunning && (
        <div className="flex items-center justify-between">
          <button
            onClick={onResetFlow}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-slate-900"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Process Another Invoice
          </button>
          {currentRun && (
            <span className="font-mono text-xs text-slate-400">
              {currentRun.filename} · {currentRun.run_id}
            </span>
          )}
        </div>
      )}

      {/* Error Banner */}
      {error && (
        <div className="rounded-xl border border-rose-300 bg-rose-50 p-4 text-sm text-rose-800">
          <p className="font-semibold">Pipeline Execution Error</p>
          <p className="mt-1 text-xs">{error}</p>
        </div>
      )}

      {/* STATE 4: Final Decision Banner + Human Reviewer Override */}
      {currentRun && !isRunning && (
        <>
          <div
            className={`rounded-2xl border p-6 shadow-sm ${
              decisionBannerStyles[currentRun.decision] || "border-slate-200 bg-white"
            }`}
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider opacity-75">
                  Final Triage Decision
                </p>
                <h2 className="mt-0.5 text-2xl font-bold">
                  {currentRun.decision_label || currentRun.decision}
                </h2>
              </div>
              <div className="text-right text-xs">
                <p className="font-bold">{currentRun.vendor_name}</p>
                <p className="mt-0.5 opacity-80">
                  Invoice: {currentRun.invoice_no} · PO: {currentRun.matched_po} · INR{" "}
                  {Number(currentRun.amount || 0).toLocaleString("en-IN")}
                </p>
              </div>
            </div>

            <p className="mt-3 text-sm leading-relaxed">{currentRun.summary}</p>

            {currentRun.human_override && (
              <div className="mt-3 rounded-lg border border-black/10 bg-white/70 px-3 py-2 text-xs">
                <span className="font-bold">Human Override Note:</span>{" "}
                {currentRun.human_override.reason}{" "}
                <span className="opacity-65">
                  ({new Date(currentRun.human_override.timestamp).toLocaleString()})
                </span>
              </div>
            )}

            <div className="mt-4">
              <button
                onClick={() => setShowExtractedJson((v) => !v)}
                className="inline-flex items-center gap-1 text-xs font-semibold opacity-80 hover:opacity-100"
              >
                {showExtractedJson ? (
                  <ChevronDown className="h-3.5 w-3.5" />
                ) : (
                  <ChevronRight className="h-3.5 w-3.5" />
                )}
                {showExtractedJson ? "Hide Extracted JSON" : "View Extracted JSON"}
              </button>
              {showExtractedJson && (
                <pre className="mt-2 max-h-60 overflow-auto rounded-xl bg-slate-900 p-3.5 text-[11px] text-slate-100">
                  {JSON.stringify(currentRun.stages?.[0]?.details_json || {}, null, 2)}
                </pre>
              )}
            </div>
          </div>

          {/* Human Reviewer Override Box */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">
              Human Reviewer Override
            </h3>
            <div className="mt-3 flex flex-col gap-3 sm:flex-row sm:items-center">
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setOverrideDecision("APPROVED")}
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-semibold transition ${
                    overrideDecision === "APPROVED"
                      ? "border-emerald-600 bg-emerald-600 text-white"
                      : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  <Check className="h-3.5 w-3.5" />
                  Force Approve
                </button>
                <button
                  type="button"
                  onClick={() => setOverrideDecision("REJECTED")}
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-semibold transition ${
                    overrideDecision === "REJECTED"
                      ? "border-rose-600 bg-rose-600 text-white"
                      : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  <X className="h-3.5 w-3.5" />
                  Force Reject
                </button>
              </div>

              <input
                type="text"
                value={overrideReason}
                onChange={(e) => setOverrideReason(e.target.value)}
                placeholder="Override Reason (e.g., Verified PO amendment over email with procurement head)"
                className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-slate-400"
              />

              <button
                type="button"
                onClick={handleSaveOverride}
                disabled={isSavingOverride}
                className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white transition hover:bg-slate-800 disabled:opacity-50"
              >
                {isSavingOverride ? "Saving..." : "Save Decision"}
              </button>
            </div>
          </div>
        </>
      )}

      {/* STATE 3 & 4: 5-Stage Live Execution Tracker */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center justify-between">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">
            5-Stage Pipeline Execution
          </h3>
          {isRunning && (
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-600">
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Running Stage {activeStepIndex + 1} of 5...
            </span>
          )}
        </div>

        <div className="mt-4 flex flex-col gap-3">
          {STAGE_LABELS.map((stageMeta, idx) => {
            if (isRunning) {
              const isStageActive = idx === activeStepIndex;
              const isStageDone = idx < activeStepIndex;
              return (
                <div
                  key={stageMeta.name}
                  className={`flex items-center justify-between rounded-xl border p-3.5 transition ${
                    isStageActive
                      ? "border-indigo-400 bg-indigo-50/50"
                      : isStageDone
                      ? "border-emerald-200 bg-emerald-50/30"
                      : "border-slate-200 bg-slate-50/40 opacity-55"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <span className="flex h-6 w-6 items-center justify-center rounded-full bg-slate-900 text-xs font-bold text-white">
                      {idx + 1}
                    </span>
                    <span className="text-sm font-semibold text-slate-900">
                      {stageMeta.name}
                    </span>
                    <TagBadge tag={stageMeta.tag} />
                  </div>
                  {isStageActive && (
                    <span className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600">
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      Executing...
                    </span>
                  )}
                  {isStageDone && (
                    <span className="text-xs font-semibold text-emerald-700">
                      Completed
                    </span>
                  )}
                  {!isStageActive && !isStageDone && (
                    <span className="text-xs text-slate-400">Queued</span>
                  )}
                </div>
              );
            }

            const stageData = currentRun?.stages?.[idx];
            if (!stageData) return null;

            const confidence = stageData.details_json?.confidence_score;
            const similarity = stageData.details_json?.cosine_similarity;
            const dupPrev = stageData.details_json?.previous_submission;
            const dupCurr = stageData.details_json?.current_submission;
            const isExpanded = !!expandedStages[idx];

            return (
              <div
                key={stageData.stage_name}
                className="rounded-xl border border-slate-200 bg-white p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-slate-900 text-xs font-bold text-white">
                      {idx + 1}
                    </span>
                    <span className="text-sm font-semibold text-slate-900">
                      {stageData.stage_name}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <TagBadge tag={stageData.ai_or_rule_tag} />
                    <StatusBadge status={stageData.status} />
                    <span className="font-mono text-xs text-slate-400">
                      {stageData.latency_ms}ms
                    </span>
                  </div>
                </div>

                <p className="mt-2 text-xs leading-relaxed text-slate-600">
                  {stageData.reasoning}
                </p>

                {typeof confidence === "number" && (
                  <div className="mt-3 rounded-lg bg-slate-50 p-2.5">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-medium text-slate-600">
                        OCR Confidence (Threshold: 0.85)
                      </span>
                      <span className="font-bold text-slate-900">
                        {(confidence * 100).toFixed(0)}% ({confidence.toFixed(2)})
                      </span>
                    </div>
                    <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-slate-200">
                      <div
                        className={`h-full rounded-full ${
                          confidence >= 0.85 ? "bg-emerald-500" : "bg-amber-500"
                        }`}
                        style={{ width: `${Math.min(100, confidence * 100)}%` }}
                      />
                    </div>
                  </div>
                )}

                {typeof similarity === "number" && (
                  <div className="mt-3 rounded-lg bg-purple-50 p-2.5">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-medium text-purple-800">
                        Semantic PO Cosine Similarity ({stageData.details_json?.embedding_model})
                      </span>
                      <span className="font-bold text-purple-950">
                        {similarity.toFixed(2)}
                      </span>
                    </div>
                    <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-purple-200">
                      <div
                        className="h-full rounded-full bg-purple-600"
                        style={{ width: `${Math.min(100, similarity * 100)}%` }}
                      />
                    </div>
                  </div>
                )}

                {stageData.details_json?.duplicate_found && dupPrev && dupCurr && (
                  <div className="mt-3 rounded-lg border border-rose-200 bg-rose-50/70 p-3">
                    <p className="text-xs font-bold text-rose-900">
                      Duplicate Match: {stageData.details_json.duplicate_rule}
                    </p>
                    <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
                      <div className="rounded-md border border-rose-200 bg-white p-2.5 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="font-bold uppercase tracking-wider text-slate-500">
                            Previous Submission
                          </span>
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-bold text-slate-700">
                            {dupPrev.file_type}
                          </span>
                        </div>
                        <p className="mt-1 truncate font-semibold text-slate-900">
                          {dupPrev.filename}
                        </p>
                        <p className="mt-0.5 text-slate-500">
                          {dupPrev.invoice_no} · INR {Number(dupPrev.amount || 0).toLocaleString("en-IN")}
                        </p>
                        <p className="mt-0.5 text-[11px] text-slate-400">
                          {new Date(dupPrev.timestamp).toLocaleString()} · {dupPrev.decision}
                        </p>
                      </div>
                      <div className="rounded-md border border-rose-200 bg-white p-2.5 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="font-bold uppercase tracking-wider text-rose-600">
                            Current Submission
                          </span>
                          <span className="rounded bg-rose-100 px-1.5 py-0.5 font-mono text-[10px] font-bold text-rose-700">
                            {dupCurr.file_type}
                          </span>
                        </div>
                        <p className="mt-1 truncate font-semibold text-slate-900">
                          {dupCurr.filename}
                        </p>
                        <p className="mt-0.5 text-slate-500">
                          {dupCurr.invoice_no} · INR {Number(dupCurr.amount || 0).toLocaleString("en-IN")}
                        </p>
                        <p className="mt-0.5 text-[11px] font-medium text-rose-600">
                          Blocked as duplicate
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                <div className="mt-2.5">
                  <button
                    onClick={() => toggleJson(idx)}
                    className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-800"
                  >
                    {isExpanded ? (
                      <ChevronDown className="h-3.5 w-3.5" />
                    ) : (
                      <ChevronRight className="h-3.5 w-3.5" />
                    )}
                    {isExpanded ? "Hide Stage JSON" : "View Stage JSON"}
                  </button>
                  {isExpanded && (
                    <pre className="mt-2 max-h-52 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100">
                      {JSON.stringify(stageData.details_json, null, 2)}
                    </pre>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
