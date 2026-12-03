import React, { useRef, useState } from "react";
import { UploadCloud, FileText, Play, Eye, RefreshCw, X } from "lucide-react";

const SAMPLE_PILL_LABELS = {
  "01_Happy_Path_ApexCloud.pdf": "01 Happy Path",
  "02_Edge_SplitPO_TechNova.pdf": "02 Split PO",
  "03_Edge_Scanned_Tolerance_BharatSteel.pdf": "03 Scanned + Tolerance",
  "04_Edge_MissingPO_SemanticMatch_MetroLogistics.pdf": "04 Missing PO",
  "05_Edge_Corrupt_MissingID_MathError.pdf": "05 Bad Math",
};

function formatBytes(bytes) {
  if (!bytes || bytes <= 0) return "PDF Document";
  if (bytes < 1024) return `${bytes} B`;
  return `${(bytes / 1024).toFixed(1)} KB`;
}

export default function InvoiceInputPanel({
  samples,
  selectedInput,
  onSelectSample,
  onSelectFile,
  onClearFile,
  onRunPipeline,
}) {
  const fileInputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);
  const [showPdfModal, setShowPdfModal] = useState(false);

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file && file.name.toLowerCase().endsWith(".pdf")) {
      onSelectFile(file);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      onSelectFile(file);
      e.target.value = "";
    }
  };

  // STATE 1: Initial Landing (Before PDF Upload)
  if (!selectedInput) {
    return (
      <div className="mx-auto mt-8 max-w-2xl">
        <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
          <div className="text-center">
            <h2 className="text-lg font-bold text-slate-900">
              Upload Vendor Invoice (PDF)
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Drop a vendor invoice below to extract fields, verify math, check duplicates, and match POs.
            </p>
          </div>

          <div
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`mt-6 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-12 text-center transition ${
              isDragging
                ? "border-slate-900 bg-slate-50"
                : "border-slate-300 hover:border-slate-400 hover:bg-slate-50/70"
            }`}
          >
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-slate-100">
              <UploadCloud className="h-6 w-6 text-slate-600" />
            </div>
            <p className="mt-3 text-sm font-semibold text-slate-800">
              Drop a PDF invoice here, or{" "}
              <span className="text-blue-600 underline">browse files</span>
            </p>
            <p className="mt-1 text-xs text-slate-400">
              Supports digital PDFs and scanned image PDFs
            </p>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,application/pdf"
              onChange={handleFileChange}
              className="hidden"
            />
          </div>

          {/* Subtle Quick Demo Samples Row */}
          <div className="mt-6 border-t border-slate-100 pt-5">
            <p className="text-center text-xs font-medium uppercase tracking-wider text-slate-400">
              Quick Demo Samples
            </p>
            <div className="mt-3 flex flex-wrap items-center justify-center gap-2">
              {samples.map((sample) => (
                <button
                  key={sample.filename}
                  onClick={() => onSelectSample(sample)}
                  className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-slate-400 hover:bg-white hover:text-slate-900"
                >
                  {SAMPLE_PILL_LABELS[sample.filename] || sample.title}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // STATE 2: File Uploaded / Ready to Run
  return (
    <div className="mx-auto mt-8 max-w-2xl">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-slate-900 text-white">
              <FileText className="h-6 w-6" />
            </div>
            <div className="min-w-0">
              <p className="text-xs font-semibold uppercase tracking-wider text-emerald-700">
                Ready to Process
              </p>
              <h2 className="truncate text-base font-bold text-slate-900">
                {selectedInput.name}
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                {formatBytes(selectedInput.sizeBytes)}
                {selectedInput.description ? ` · ${selectedInput.description}` : ""}
              </p>
            </div>
          </div>
        </div>

        <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-5">
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowPdfModal(true)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              <Eye className="h-4 w-4" />
              View PDF
            </button>
            <button
              onClick={onClearFile}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs font-semibold text-slate-600 transition hover:bg-slate-100"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Change File
            </button>
          </div>

          <button
            onClick={onRunPipeline}
            className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-slate-800"
          >
            <Play className="h-4 w-4 fill-current" />
            Run Pipeline
          </button>
        </div>
      </div>

      {/* Slide-over / Modal PDF Preview */}
      {showPdfModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-end bg-slate-900/50">
          <div className="flex h-full w-full max-w-2xl flex-col bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
              <div className="flex items-center gap-2">
                <FileText className="h-4 w-4 text-slate-500" />
                <span className="text-sm font-bold text-slate-900">
                  {selectedInput.name}
                </span>
              </div>
              <button
                onClick={() => setShowPdfModal(false)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="flex-1 bg-slate-100 p-4">
              <iframe
                src={selectedInput.previewUrl}
                title="Invoice PDF Preview"
                className="h-full w-full rounded-lg border border-slate-200 bg-white"
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
