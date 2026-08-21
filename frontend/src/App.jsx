import { useEffect, useState } from "react";
import UploadPanel from "./components/UploadPanel";
import RiskBadge from "./components/RiskBadge";
import RequirementsTable from "./components/RequirementsTable";
import RecommendationsPanel from "./components/RecommendationsPanel";
import RfpHistoryList from "./components/RfpHistoryList";
import { listRfps, getRfp, healthCheck } from "./api";

export default function App() {
  const [history, setHistory] = useState([]);
  const [active, setActive] = useState(null);
  const [mockMode, setMockMode] = useState(null);

  async function refreshHistory() {
    try {
      const items = await listRfps();
      setHistory(items);
    } catch {
      // backend may not be up yet; ignore
    }
  }

  useEffect(() => {
    refreshHistory();
    healthCheck()
      .then((h) => setMockMode(h.mock_llm))
      .catch(() => setMockMode(null));
  }, []);

  async function handleProcessed(doc) {
    setActive(doc);
    refreshHistory();
  }

  async function handleSelect(id) {
    const doc = await getRfp(id);
    setActive(doc);
  }

  return (
    <div className="min-h-screen bg-slate-950">
      <header className="border-b border-slate-800 bg-slate-900/60 px-6 py-4">
        <div className="mx-auto flex max-w-7xl items-center justify-between">
          <div>
            <h1 className="text-lg font-bold text-slate-100">Intelligent RFP Risk & Compliance Auditor</h1>
            <p className="text-sm text-slate-400">Extract requirements, score compliance risk, and get mitigation recommendations</p>
          </div>
          {mockMode !== null && (
            <span
              className={`rounded-full px-3 py-1 text-xs font-medium ${
                mockMode ? "bg-amber-500/15 text-amber-400" : "bg-emerald-500/15 text-emerald-400"
              }`}
            >
              {mockMode ? "Offline heuristic mode (no Gemini key set)" : "Gemini live mode"}
            </span>
          )}
        </div>
      </header>

      <main className="mx-auto grid max-w-7xl grid-cols-1 gap-6 px-6 py-6 lg:grid-cols-[280px_1fr]">
        <aside className="flex flex-col gap-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <h2 className="mb-3 text-sm font-semibold text-slate-300">Analyzed RFPs</h2>
            <RfpHistoryList items={history} activeId={active?.id} onSelect={handleSelect} />
          </div>
        </aside>

        <section className="flex flex-col gap-6">
          <UploadPanel onProcessed={handleProcessed} />

          {active && (
            <div className="flex flex-col gap-6">
              <div className="flex flex-col items-start gap-6 rounded-xl border border-slate-800 bg-slate-900/60 p-6 sm:flex-row sm:items-center">
                <RiskBadge score={active.overall_risk_score} level={active.risk_level} />
                <div>
                  <h2 className="text-xl font-bold text-slate-100">{active.title}</h2>
                  {active.source_filename && (
                    <p className="text-sm text-slate-500">{active.source_filename}</p>
                  )}
                  {active.summary && <p className="mt-2 text-sm text-slate-300">{active.summary}</p>}
                </div>
              </div>

              <div>
                <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-400">
                  Extracted Requirements ({active.requirements?.length || 0})
                </h3>
                <RequirementsTable requirements={active.requirements} />
              </div>

              <div>
                <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-400">
                  AI-Generated Risk Mitigation Recommendations
                </h3>
                <RecommendationsPanel recommendations={active.recommendations} />
              </div>
            </div>
          )}

          {!active && (
            <div className="rounded-xl border border-dashed border-slate-800 p-10 text-center text-slate-500">
              Upload or paste an RFP above to see its risk score, extracted requirements, and mitigation recommendations.
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
