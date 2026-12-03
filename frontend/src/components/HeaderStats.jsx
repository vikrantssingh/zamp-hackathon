import React from "react";
import { RotateCcw, Activity, CheckCircle2, AlertTriangle, XCircle } from "lucide-react";

export default function HeaderStats({
  stats,
  activeTab,
  onTabChange,
  runsCount,
  onReset,
  isResetting,
}) {
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto max-w-6xl px-6 py-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          {/* Brand Title */}
          <div className="flex items-center gap-2.5">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-slate-900 text-sm font-bold text-white">
              Z
            </span>
            <div>
              <h1 className="text-base font-bold tracking-tight text-slate-900 sm:text-lg">
                Zamp AP — Autonomous Invoice Triage
              </h1>
              <p className="text-xs text-slate-500">
                Multimodal Gemini AI + Deterministic AP Rules
              </p>
            </div>
          </div>

          {/* Compact KPI Counters + Tab Switcher + Reset */}
          <div className="flex flex-wrap items-center gap-2.5">
            <div className="flex flex-wrap items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs">
              <span className="inline-flex items-center gap-1 font-medium text-slate-600">
                <Activity className="h-3.5 w-3.5 text-slate-500" />
                Runs: <strong className="text-slate-900">{stats?.total_runs ?? 0}</strong>
              </span>
              <span className="text-slate-300">|</span>
              <span className="inline-flex items-center gap-1 font-medium text-emerald-700">
                <CheckCircle2 className="h-3.5 w-3.5" />
                Auto-Approved:{" "}
                <strong>{stats?.auto_approved_pct ?? 0}%</strong>
              </span>
              <span className="text-slate-300">|</span>
              <span className="inline-flex items-center gap-1 font-medium text-amber-700">
                <AlertTriangle className="h-3.5 w-3.5" />
                Escalated: <strong>{stats?.escalated_count ?? 0}</strong>
              </span>
              <span className="text-slate-300">|</span>
              <span className="inline-flex items-center gap-1 font-medium text-rose-700">
                <XCircle className="h-3.5 w-3.5" />
                Rejected: <strong>{stats?.rejected_count ?? 0}</strong>
              </span>
            </div>

            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-0.5 text-xs font-semibold">
              <button
                onClick={() => onTabChange("workspace")}
                className={`rounded-md px-3 py-1.5 transition ${
                  activeTab === "workspace"
                    ? "bg-white text-slate-900 shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Live Triage
              </button>
              <button
                onClick={() => onTabChange("history")}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 transition ${
                  activeTab === "history"
                    ? "bg-white text-slate-900 shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Run History
                <span className="rounded-full bg-slate-200 px-1.5 py-0.5 text-[10px] font-bold text-slate-700">
                  {runsCount}
                </span>
              </button>
            </div>

            <button
              onClick={onReset}
              disabled={isResetting}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:opacity-50"
            >
              <RotateCcw className={`h-3.5 w-3.5 ${isResetting ? "animate-spin" : ""}`} />
              {isResetting ? "Resetting..." : "Reset Demo Data"}
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
