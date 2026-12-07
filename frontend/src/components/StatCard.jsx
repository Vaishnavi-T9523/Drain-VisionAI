import React from "react";

export default function StatCard({ title, value, subtitle, icon: Icon, accent = "cyan" }) {
  const accentMap = {
    cyan: "from-cyan-500/20 to-teal-500/5 border-cyan-500/25 text-cyan-300",
    emerald: "from-emerald-500/20 to-teal-500/5 border-emerald-500/25 text-emerald-300",
    amber: "from-amber-500/20 to-orange-500/5 border-amber-500/25 text-amber-300",
    rose: "from-rose-500/20 to-red-500/5 border-rose-500/25 text-rose-300",
    blue: "from-sky-500/20 to-blue-600/5 border-sky-500/25 text-sky-300",
  };

  return (
    <div className="glass-panel rounded-2xl p-4 sm:p-5 transition-all duration-200 hover:border-cyan-400/35">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{title}</p>
          <p className="mt-2 text-2xl sm:text-3xl font-bold tracking-tight text-white">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-slate-400">{subtitle}</p>}
        </div>
        {Icon && (
          <div
            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border bg-gradient-to-br ${accentMap[accent] || accentMap.cyan}`}
          >
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </div>
  );
}
