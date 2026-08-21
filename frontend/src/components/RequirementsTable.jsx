const CATEGORY_LABELS = {
  budget: "Budget",
  timeline: "Timeline",
  penalty: "Penalty Clause",
  skill: "Tech Skill",
};

const CATEGORY_COLORS = {
  budget: "bg-sky-500/15 text-sky-400",
  timeline: "bg-violet-500/15 text-violet-400",
  penalty: "bg-red-500/15 text-red-400",
  skill: "bg-teal-500/15 text-teal-400",
};

export default function RequirementsTable({ requirements }) {
  if (!requirements?.length) {
    return <p className="text-sm text-slate-500">No requirements extracted.</p>;
  }

  return (
    <div className="overflow-x-auto rounded-xl border border-slate-800">
      <table className="w-full text-left text-sm">
        <thead className="bg-slate-900/80 text-xs uppercase tracking-wide text-slate-400">
          <tr>
            <th className="px-4 py-3">Category</th>
            <th className="px-4 py-3">Requirement</th>
            <th className="px-4 py-3">Value</th>
            <th className="px-4 py-3">Detail</th>
            <th className="px-4 py-3">Risk</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800">
          {requirements.map((req) => (
            <tr key={req.id} className={req.is_high_risk ? "bg-red-500/5" : "hover:bg-slate-900/40"}>
              <td className="px-4 py-3">
                <span className={`rounded-full px-2 py-1 text-xs font-medium ${CATEGORY_COLORS[req.category] || ""}`}>
                  {CATEGORY_LABELS[req.category] || req.category}
                </span>
              </td>
              <td className="px-4 py-3 font-medium text-slate-200">{req.title}</td>
              <td className="px-4 py-3 text-slate-400">{req.value || "--"}</td>
              <td className="max-w-md px-4 py-3 text-slate-400">
                <span title={req.detail}>{req.detail ? truncate(req.detail, 120) : "--"}</span>
                {req.is_high_risk && req.risk_reason && (
                  <p className="mt-1 text-xs text-red-400">⚠ {req.risk_reason}</p>
                )}
              </td>
              <td className="px-4 py-3">
                {req.is_high_risk ? (
                  <span className="rounded-full bg-red-500/15 px-2 py-1 text-xs font-semibold text-red-400">
                    High ({req.risk_weight})
                  </span>
                ) : (
                  <span className="rounded-full bg-slate-700/40 px-2 py-1 text-xs text-slate-400">
                    Low ({req.risk_weight})
                  </span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function truncate(str, n) {
  return str.length > n ? str.slice(0, n) + "..." : str;
}
