const PRIORITY_STYLES = {
  high: "border-red-500/40 bg-red-500/5",
  medium: "border-amber-500/40 bg-amber-500/5",
  low: "border-slate-700 bg-slate-900/40",
};

const PRIORITY_LABEL = {
  high: "text-red-400",
  medium: "text-amber-400",
  low: "text-slate-400",
};

export default function RecommendationsPanel({ recommendations }) {
  if (!recommendations?.length) {
    return <p className="text-sm text-slate-500">No recommendations generated.</p>;
  }

  const ordered = [...recommendations].sort((a, b) => {
    const rank = { high: 0, medium: 1, low: 2 };
    return (rank[a.priority] ?? 3) - (rank[b.priority] ?? 3);
  });

  return (
    <div className="flex flex-col gap-3">
      {ordered.map((rec) => (
        <div key={rec.id} className={`rounded-lg border p-4 ${PRIORITY_STYLES[rec.priority] || PRIORITY_STYLES.low}`}>
          <div className="mb-1 flex items-center justify-between">
            <span className={`text-xs font-bold uppercase tracking-wide ${PRIORITY_LABEL[rec.priority] || ""}`}>
              {rec.priority} priority
            </span>
          </div>
          <p className="text-sm text-slate-200">{rec.recommendation}</p>
        </div>
      ))}
    </div>
  );
}
