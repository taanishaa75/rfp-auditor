import RiskBadge from "./RiskBadge";

export default function RfpHistoryList({ items, activeId, onSelect }) {
  if (!items?.length) {
    return <p className="px-2 text-sm text-slate-500">No RFPs analyzed yet.</p>;
  }

  return (
    <div className="flex flex-col gap-1">
      {items.map((item) => (
        <button
          key={item.id}
          onClick={() => onSelect(item.id)}
          className={`flex items-center justify-between gap-3 rounded-lg px-3 py-2 text-left text-sm transition ${
            activeId === item.id ? "bg-indigo-600/20 ring-1 ring-indigo-500/50" : "hover:bg-slate-800/60"
          }`}
        >
          <div className="min-w-0">
            <p className="truncate font-medium text-slate-200">{item.title}</p>
            <p className="text-xs text-slate-500">{new Date(item.created_at).toLocaleString()}</p>
          </div>
          <RiskBadge score={item.overall_risk_score} level={item.risk_level} size="sm" />
        </button>
      ))}
    </div>
  );
}
