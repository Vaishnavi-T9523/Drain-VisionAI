import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText } from "lucide-react";
import { api } from "../api/client";
import { RiskBadge } from "../components/RiskBadge";
import LoadingSpinner from "../components/LoadingSpinner";

export default function ReportsPage() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .getReportPreview()
      .then(setReport)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Compiling drainage analytics report..." />;
  if (error) {
    return (
      <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-200">
        {error}
      </div>
    );
  }

  const s = report.summary;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Reports & Analytics</h1>
          <p className="text-sm text-slate-400">
            Drainage health summary, risk distribution, ML anomalies, and inspection priorities.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <a
            href={api.downloadReportUrl("pdf")}
            download
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-teal-500 px-4 py-2 text-xs font-bold text-slate-950 hover:brightness-110"
          >
            <FileText className="h-4 w-4" />
            Download PDF Report
          </a>
          <a
            href={api.downloadReportUrl("csv")}
            download
            className="inline-flex items-center gap-2 rounded-xl border border-cyan-500/40 bg-cyan-500/15 px-4 py-2 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25"
          >
            <FileSpreadsheet className="h-4 w-4" />
            Download CSV Dataset
          </a>
        </div>
      </div>

      {/* Summary metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          { label: "Total Locations", val: s.total_locations },
          { label: "High-Risk Sites", val: s.high_risk_locations },
          { label: "Avg Water Level", val: `${s.average_water_level_cm} cm` },
          { label: "ML Anomalies Logged", val: s.anomalies_recorded },
        ].map((item) => (
          <div key={item.label} className="glass-panel rounded-2xl p-4">
            <p className="text-xs text-slate-400">{item.label}</p>
            <p className="mt-1 text-2xl font-bold text-white">{item.val}</p>
          </div>
        ))}
      </div>

      {/* Inspection Priority Preview */}
      <div className="glass-panel rounded-2xl p-5">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-base font-semibold text-white">
            Suggested Inspection Priorities
          </h2>
          <span className="inline-flex items-center gap-1 text-xs text-slate-400">
            <Download className="h-3.5 w-3.5" /> Ready for PDF / CSV export
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400 uppercase">
                <th className="py-2 pr-4">Location</th>
                <th className="py-2 pr-4">Water / Rain</th>
                <th className="py-2 pr-4">Risk</th>
                <th className="py-2 pr-4">Priority</th>
                <th className="py-2">Recommended Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {report.locations_prioritized.map((loc) => (
                <tr key={loc.id}>
                  <td className="py-2.5 pr-4">
                    <span className="font-semibold text-cyan-300">{loc.code}</span>{" "}
                    <span className="text-white">{loc.name}</span>
                  </td>
                  <td className="py-2.5 pr-4 text-slate-300">
                    {loc.water_level_cm} cm • {loc.rainfall_mm} mm/hr
                  </td>
                  <td className="py-2.5 pr-4">
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-white">{loc.risk_score}</span>
                      <RiskBadge level={loc.risk_level} />
                    </div>
                  </td>
                  <td className="py-2.5 pr-4 text-slate-200">{loc.inspection_priority}</td>
                  <td className="py-2.5 text-slate-400">{loc.recommended_action}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Detected Anomalies */}
      <div className="glass-panel rounded-2xl p-5">
        <h2 className="text-base font-semibold text-white mb-3">
          Recent Scikit-learn IsolationForest Anomalies
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400 uppercase">
                <th className="py-2 pr-4">Location</th>
                <th className="py-2 pr-4">Water Level</th>
                <th className="py-2 pr-4">Delta</th>
                <th className="py-2 pr-4">Anomaly Score</th>
                <th className="py-2">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {report.anomalies.slice(0, 10).map((an) => (
                <tr key={an.id}>
                  <td className="py-2.5 pr-4 font-semibold text-white">
                    {an.location_code} — {an.location_name}
                  </td>
                  <td className="py-2.5 pr-4 text-slate-200">{an.water_level_cm} cm</td>
                  <td className="py-2.5 pr-4 text-rose-300">{an.delta_cm} cm</td>
                  <td className="py-2.5 pr-4 font-bold text-amber-300">{an.anomaly_score}</td>
                  <td className="py-2.5 text-slate-400">{an.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
