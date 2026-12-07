import React from "react";

export function RiskBadge({ level }) {
  const normalized = (level || "Low").toLowerCase();
  const styles =
    normalized === "high" || normalized === "critical"
      ? "bg-rose-500/15 text-rose-300 border-rose-500/35"
      : normalized === "medium" || normalized === "moderate"
      ? "bg-amber-500/15 text-amber-300 border-amber-500/35"
      : "bg-emerald-500/15 text-emerald-300 border-emerald-500/35";

  const dot =
    normalized === "high" || normalized === "critical"
      ? "bg-rose-400"
      : normalized === "medium" || normalized === "moderate"
      ? "bg-amber-400"
      : "bg-emerald-400";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${styles}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      {level}
    </span>
  );
}

export function StatusBadge({ status }) {
  const val = (status || "").toLowerCase();
  let cls = "bg-slate-500/15 text-slate-300 border-slate-500/30";
  if (val === "online" || val === "resolved" || val === "clear") {
    cls = "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
  } else if (val === "acknowledged" || val === "partial blockage") {
    cls = "bg-amber-500/15 text-amber-300 border-amber-500/30";
  } else if (val === "anomaly" || val === "active" || val === "severe blockage") {
    cls = "bg-rose-500/15 text-rose-300 border-rose-500/30";
  }
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium ${cls}`}>
      {status}
    </span>
  );
}
