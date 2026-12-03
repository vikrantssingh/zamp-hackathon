import React, { useState } from "react";
import { Eye, X, CheckCircle2, XCircle, AlertTriangle } from "lucide-react";

function DecisionPill({ decision, label }) {
  const isApproved =
    decision === "AUTO-APPROVED" ||
    decision === "APPROVED (HUMAN)" ||
    decision === "MANUALLY APPROVED";
  const isRejected = decision === "REJECTED" || decision === "MANUALLY REJECTED";
  const cls = isApproved
    ? "bg-emerald-50 text-emerald-700 border-emerald-200"
    : isRejected
    ? "bg-rose-50 text-rose-700 border-rose-200"
    : "bg-amber-50 text-amber-700 border-amber-200";
  return (
    <span className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      {label || decision}
    </span>
  );
}

export default function RunHistoryTable({ runs, onOverrideRun }) {
  const [inspectedRun, setInspectedRun] = useState(null);
  const [modalNote, setModalNote] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleModalOverride = async (decision) => {
    if (!inspectedRun || !onOverrideRun) return;
    setIsSubmitting(true);
    const updated = await onOverrideRun(inspectedRun.run_id, decision, modalNote);
    if (updated) {
      setInspectedRun(updated);
      setModalNote("");
    }
    setIsSubmitting(false);
  };

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-700">
          Run History Dashboard ({runs.length})
        </h2>
        <span className="text-xs text-slate-400">Persisted in backend/data/run_history.json</span>
      </div>

      <div className="mt-4 overflow-x-auto">
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <th className="py-3 pr-4">Timestamp</th>
              <th className="py-3 pr-4">Invoice #</th>
              <th className="py-3 pr-4">Vendor</th>
              <th className="py-3 pr-4">Matched PO</th>
              <th className="py-3 pr-4 text-right">Amount</th>
              <th className="py-3 pr-4 text-right">Variance %</th>
              <th className="py-3 pr-4">Decision</th>
              <th className="py-3 text-right">Audit</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {runs.map((run) => (
              <tr key={run.run_id} className="hover:bg-slate-50">
                <td className="whitespace-nowrap py-3 pr-4 text-xs text-slate-500">
                  {new Date(run.timestamp).toLocaleString()}
                </td>
                <td className="whitespace-nowrap py-3 pr-4 font-mono text-xs font-medium text-slate-900">
                  {run.invoice_no}
                </td>
                <td className="py-3 pr-4 font-medium text-slate-800">{run.vendor_name}</td>
                <td className="whitespace-nowrap py-3 pr-4 font-mono text-xs text-slate-600">
                  {run.matched_po}
                </td>
                <td className="whitespace-nowrap py-3 pr-4 text-right font-mono text-xs font-semibold text-slate-900">
                  INR {Number(run.amount || 0).toLocaleString("en-IN")}
                </td>
                <td className="whitespace-nowrap py-3 pr-4 text-right font-mono text-xs text-slate-600">
                  {run.variance_pct > 0 ? `+${run.variance_pct}%` : `${run.variance_pct}%`}
                </td>
                <td className="py-3 pr-4">
                  <DecisionPill decision={run.decision} label={run.decision_label} />
                </td>
                <td className="py-3 text-right">
                  <button
                    onClick={() => setInspectedRun(run)}
                    className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    Inspect Run
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Inspect Run Modal */}
      {inspectedRun && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="max-h-[85vh] w-full max-w-3xl overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-start justify-between gap-4 border-b border-slate-200 pb-4">
              <div>
                <p className="text-xs font-mono text-slate-400">{inspectedRun.run_id}</p>
                <h3 className="mt-1 text-lg font-bold text-slate-900">
                  {inspectedRun.vendor_name} — {inspectedRun.invoice_no}
                </h3>
                <p className="mt-1 text-xs text-slate-500">File: {inspectedRun.filename}</p>
              </div>
              <button
                onClick={() => setInspectedRun(null)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-4 rounded-lg bg-slate-50 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <DecisionPill
                  decision={inspectedRun.decision}
                  label={inspectedRun.decision_label}
                />
                <span className="font-mono text-sm font-bold text-slate-900">
                  INR {Number(inspectedRun.amount || 0).toLocaleString("en-IN")}
                </span>
              </div>
              <p className="mt-2 text-sm text-slate-700">{inspectedRun.summary}</p>

              <div className="mt-4 border-t border-slate-200 pt-3">
                <p className="text-xs font-bold uppercase tracking-wider text-slate-700">
                  Manual Override / Review Decision (With Note)
                </p>
                <div className="mt-2 flex flex-col gap-2 sm:flex-row">
                  <input
                    type="text"
                    value={modalNote}
                    onChange={(e) => setModalNote(e.target.value)}
                    placeholder="Add reason / note for changing decision..."
                    className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-slate-400"
                  />
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => handleModalOverride("APPROVED")}
                      disabled={isSubmitting}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Force Approve
                    </button>
                    <button
                      onClick={() => handleModalOverride("REJECTED")}
                      disabled={isSubmitting}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
                    >
                      <XCircle className="h-3.5 w-3.5" />
                      Force Reject
                    </button>
                  </div>
                </div>
              </div>
            </div>

            <div className="mt-5 flex flex-col gap-3">
              {inspectedRun.stages?.map((stage, idx) => (
                <div key={idx} className="rounded-lg border border-slate-200 p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-slate-900">
                      {idx + 1}. {stage.stage_name}
                    </span>
                    <div className="flex items-center gap-2 text-xs">
                      <span className="rounded bg-slate-100 px-2 py-0.5 font-medium text-slate-700">
                        {stage.ai_or_rule_tag}
                      </span>
                      <span className="font-semibold text-slate-700">{stage.status}</span>
                      <span className="font-mono text-slate-400">{stage.latency_ms}ms</span>
                    </div>
                  </div>
                  <p className="mt-1.5 text-xs text-slate-600">{stage.reasoning}</p>
                  <pre className="mt-2 max-h-40 overflow-auto rounded bg-slate-900 p-2.5 text-[11px] text-slate-100">
                    {JSON.stringify(stage.details_json, null, 2)}
                  </pre>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
