import React, { useEffect, useState } from "react";
import HeaderStats from "./components/HeaderStats.jsx";
import InvoiceInputPanel from "./components/InvoiceInputPanel.jsx";
import PipelineTracker from "./components/PipelineTracker.jsx";
import RunHistoryTable from "./components/RunHistoryTable.jsx";

const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

export default function App() {
  const [activeTab, setActiveTab] = useState("workspace");
  const [samples, setSamples] = useState([]);
  const [stats, setStats] = useState({});
  const [runs, setRuns] = useState([]);

  // Progressive 4-state flow:
  // State 1: selectedInput = null
  // State 2: selectedInput = { type: 'sample'|'file', name, sizeBytes, previewUrl, description, file? }
  // State 3: isRunning = true
  // State 4: currentRun != null
  const [selectedInput, setSelectedInput] = useState(null);
  const [currentRun, setCurrentRun] = useState(null);
  const [isRunning, setIsRunning] = useState(false);
  const [activeStepIndex, setActiveStepIndex] = useState(0);
  const [isResetting, setIsResetting] = useState(false);
  const [error, setError] = useState("");

  const fetchHistory = async () => {
    const res = await fetch(`${API_BASE}/api/history`);
    if (res.ok) {
      const data = await res.json();
      setStats(data.stats);
      setRuns(data.runs);
    }
  };

  useEffect(() => {
    const init = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/samples`);
        if (res.ok) {
          setSamples(await res.json());
        }
        await fetchHistory();
      } catch (err) {
        setError("Cannot reach backend API. Make sure FastAPI is running on port 8000.");
      }
    };
    init();
  }, []);

  const handleSelectSample = (sample) => {
    setError("");
    setCurrentRun(null);
    setSelectedInput({
      type: "sample",
      name: sample.filename,
      sizeBytes: sample.size_bytes || 0,
      previewUrl: `${API_BASE}/api/samples/${encodeURIComponent(sample.filename)}`,
      description: sample.description,
    });
  };

  const handleSelectFile = (file) => {
    setError("");
    setCurrentRun(null);
    setSelectedInput({
      type: "file",
      name: file.name,
      sizeBytes: file.size,
      previewUrl: URL.createObjectURL(file),
      file,
    });
  };

  const handleResetFlow = () => {
    setSelectedInput(null);
    setCurrentRun(null);
    setError("");
  };

  const handleRunPipeline = async () => {
    if (!selectedInput) return;
    setError("");
    setIsRunning(true);
    setActiveStepIndex(0);

    const timer = setInterval(() => {
      setActiveStepIndex((prev) => (prev < 4 ? prev + 1 : 4));
    }, 650);

    try {
      let res;
      if (selectedInput.type === "sample") {
        res = await fetch(
          `${API_BASE}/api/process-sample/${encodeURIComponent(selectedInput.name)}`,
          { method: "POST" }
        );
      } else {
        const formData = new FormData();
        formData.append("file", selectedInput.file);
        res = await fetch(`${API_BASE}/api/process-upload`, {
          method: "POST",
          body: formData,
        });
      }

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Pipeline execution failed.");
      }
      setCurrentRun(data);
      await fetchHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      clearInterval(timer);
      setIsRunning(false);
    }
  };

  const handleOverrideRun = async (runId, decision, reason = "") => {
    setError("");
    try {
      const res = await fetch(`${API_BASE}/api/runs/${encodeURIComponent(runId)}/override`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ decision, reason }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Failed to save override.");
      }
      setStats(data.stats);
      setRuns(data.runs);
      if (currentRun?.run_id === runId) {
        setCurrentRun(data.run);
      }
      return data.run;
    } catch (err) {
      setError(err.message);
      return null;
    }
  };

  const handleResetDemo = async () => {
    setIsResetting(true);
    setError("");
    try {
      const res = await fetch(`${API_BASE}/api/reset`, { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        setStats(data.stats);
        setRuns(data.runs);
        handleResetFlow();
      }
    } catch (err) {
      setError("Failed to reset demo data.");
    } finally {
      setIsResetting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <HeaderStats
        stats={stats}
        activeTab={activeTab}
        onTabChange={setActiveTab}
        runsCount={runs.length}
        onReset={handleResetDemo}
        isResetting={isResetting}
      />

      <main className="mx-auto max-w-6xl px-6 py-6">
        {activeTab === "history" ? (
          <RunHistoryTable runs={runs} onOverrideRun={handleOverrideRun} />
        ) : isRunning || currentRun || error ? (
          <PipelineTracker
            currentRun={currentRun}
            isRunning={isRunning}
            activeStepIndex={activeStepIndex}
            error={error}
            onOverrideRun={handleOverrideRun}
            onResetFlow={handleResetFlow}
          />
        ) : (
          <InvoiceInputPanel
            samples={samples}
            selectedInput={selectedInput}
            onSelectSample={handleSelectSample}
            onSelectFile={handleSelectFile}
            onClearFile={handleResetFlow}
            onRunPipeline={handleRunPipeline}
          />
        )}
      </main>
    </div>
  );
}
