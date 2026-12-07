import React, { useEffect, useState } from "react";
import { AlertTriangle, Check, CheckCheck, RefreshCw } from "lucide-react";
import { api } from "../api/client";
import { RiskBadge, StatusBadge } from "../components/RiskBadge";
import LoadingSpinner from "../components/LoadingSpinner";

export default function AlertsPage() {
  const [alerts, setAlerts] = useState([]);
  const [statusFilter, setStatusFilter] = useState("All");
  const [severityFilter, setSeverityFilter] = useState("All");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchAlerts = async (s = statusFilter, sev = severityFilter) => {
    try {
      const data = await api.getAlerts(s, sev);
      setAlerts(data);
      setError("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAlerts();
  }, [statusFilter, severityFilter]);

  const handleAction = async (id, nextStatus) => {
    try {
      await api.updateAlertStatus(id, nextStatus);
      await fetchAlerts();
    } catch (err) {
      setError(err.message);
    }
  };

  if (loading) return <LoadingSpinner label="Loading alert queue and history..." />;

  const activeCount = alerts.filter((a) => a.status === "Active").length;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Alert Management</h1>
          <p className="text-sm text-slate-400">
            Threshold breaches, sudden water surges, anomaly alerts, and high-risk escalations.
          </p>
        </div>

        <button
          onClick={() => fetchAlerts()}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs text-slate-300 hover:text-white"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh Alerts
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      {/* Filters */}
      <div className="glass-panel rounded-2xl p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs text-slate-400 mr-1">Status:</span>
          {["All", "Active", "Acknowledged", "Resolved"].map((s) => (
            <button
              key={s}
              onClick={() => setStatusFilter(s)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold border transition ${
                statusFilter === s
                  ? "border-cyan-400 bg-cyan-500/20 text-cyan-200"
                  : "border-slate-700 bg-slate-900 text-slate-300"
              }`}
            >
              {s}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs text-slate-400 mr-1">Severity:</span>
          {["All", "Critical", "High", "Medium", "Low"].map((sev) => (
            <button
              key={sev}
              onClick={() => setSeverityFilter(sev)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold border transition ${
                severityFilter === sev
                  ? "border-teal-400 bg-teal-500/20 text-teal-200"
                  : "border-slate-700 bg-slate-900 text-slate-300"
              }`}
            >
              {sev}
            </button>
          ))}
        </div>
      </div>

      {/* Alert List */}
      <div className="space-y-3">
        {alerts.length === 0 ? (
          <div className="glass-panel rounded-2xl p-10 text-center text-sm text-slate-400">
            No alerts match the current filter.
          </div>
        ) : (
          alerts.map((alert) => (
            <div
              key={alert.id}
              className="glass-panel rounded-2xl p-4 sm:p-5 flex flex-col gap-4 md:flex-row md:items-center md:justify-between"
            >
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-amber-400" />
                  <span className="text-xs font-bold text-cyan-300">{alert.location_code}</span>
                  <span className="text-sm font-bold text-white">{alert.location_name}</span>
                  <RiskBadge level={alert.severity} />
                  <StatusBadge status={alert.status} />
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300">
                    {alert.category}
                  </span>
                </div>

                <p className="text-xs text-slate-200">{alert.reason}</p>

                <div className="flex flex-wrap items-center gap-4 text-[11px] text-slate-400">
                  <span>Water Level: {alert.water_level_cm} cm</span>
                  <span>Risk Score: {alert.risk_score}/100</span>
                  <span>Created: {new Date(alert.created_at).toLocaleString()}</span>
                  {alert.acknowledged_by && (
                    <span className="text-teal-300">
                      Handled by {alert.acknowledged_by} at{" "}
                      {new Date(alert.acknowledged_at).toLocaleTimeString()}
                    </span>
                  )}
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2 shrink-0">
                {alert.status === "Active" && (
                  <button
                    onClick={() => handleAction(alert.id, "Acknowledged")}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-amber-500/40 bg-amber-500/15 px-3 py-1.5 text-xs font-semibold text-amber-200 hover:bg-amber-500/25"
                  >
                    <Check className="h-3.5 w-3.5" />
                    Acknowledge
                  </button>
                )}
                {alert.status !== "Resolved" && (
                  <button
                    onClick={() => handleAction(alert.id, "Resolved")}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-500/40 bg-emerald-500/15 px-3 py-1.5 text-xs font-semibold text-emerald-200 hover:bg-emerald-500/25"
                  >
                    <CheckCheck className="h-3.5 w-3.5" />
                    Resolve
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </div>

      <p className="text-xs text-slate-400">
        Showing {alerts.length} alerts ({activeCount} active).
      </p>
    </div>
  );
}
