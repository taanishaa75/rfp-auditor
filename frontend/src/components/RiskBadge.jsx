const LEVEL_STYLES = {
  low: "bg-emerald-500/15 text-emerald-400 ring-emerald-500/40",
  medium: "bg-amber-500/15 text-amber-400 ring-amber-500/40",
  high: "bg-orange-500/15 text-orange-400 ring-orange-500/40",
  critical: "bg-red-500/15 text-red-400 ring-red-500/40",
};

export default function RiskBadge({ score, level, size = "lg" }) {
  const styles = LEVEL_STYLES[level] || LEVEL_STYLES.medium;
  const dims = size === "lg" ? "h-28 w-28 text-3xl" : "h-14 w-14 text-sm";

  return (
    <div className="flex flex-col items-center gap-2">
      <div
        className={`flex ${dims} items-center justify-center rounded-full font-bold ring-2 ${styles}`}
        title={`Overall compliance risk score`}
      >
        {score != null ? Math.round(score) : "--"}
      </div>
      {size === "lg" && (
        <span className={`rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-wide ring-1 ${styles}`}>
          {level || "unknown"} risk
        </span>
      )}
    </div>
  );
}
