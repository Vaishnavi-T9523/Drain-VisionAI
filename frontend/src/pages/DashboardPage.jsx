import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  CheckCircle2,
  CloudRain,
  Droplets,
  Gauge,
  MapPin,
  Play,
  RefreshCw,
  ShieldAlert,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import StatCard from "../components/StatCard";
import { RiskBadge, StatusBadge } from "../components/RiskBadge";
import LoadingSpinner from "../components/LoadingSpinner";

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [simulating, setSimulating] = useState(false);
  const [simMessage, setSimMessage] = useState("");
  const [error, setError] = useState("");

  const loadDashboard = async () => {
    try {
      const res = await api.getDashboard();
      setData(res);
      setError("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const handleQuickSim = async (scenario) => {
    setSimulating(true);
    try {
      const res = await api.simulateSensors(scenario, 1.0);
      setSimMessage(
        `Simulated '${res.scenario}' across ${res.updated_locations} locations (${res.new_alerts_generated} new alerts, ${res.anomalies_detected} anomalies).`
      );
      await loadDashboard();
    } catch (err) {
      setError(err.message);
    } finally {
      setSimulating(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading drainage command dashboard..." />;
  if (error && !data) {
    return (
      <div className="rounded-2xl border border-rose-500/30 bg-rose-500/10 p-6 text-rose-200">
        Failed to load dashboard: {error}
      </div>
    );
  }

  const { kpis, risk_distribution, water_trend, zone_summary, top_risk_locations, recent_alerts } =
    data;

  return (
    <div className="space-y-6">
      {/* Header row */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">
            Urban Drainage Command Dashboard
          </h1>
          <p className="text-sm text-slate-400">
            Real-time simulated IoT overview, rainfall load, and flood risk prioritization.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => handleQuickSim("normal")}
            disabled={simulating}
            className="inline-flex items-center gap-2 rounded-xl border border-cyan-500/35 bg-cyan-500/15 px-3.5 py-2 text-xs font-semibold text-cyan-200 transition hover:bg-cyan-500/25 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            Step Simulation
          </button>
          <button
            onClick={() => handleQuickSim("rain_surge")}
            disabled={simulating}
            className="inline-flex items-center gap-2 rounded-xl border border-amber-500/35 bg-amber-500/15 px-3.5 py-2 text-xs font-semibold text-amber-200 transition hover:bg-amber-500/25 disabled:opacity-50"
          >
            <CloudRain className="h-3.5 w-3.5" />
            Simulate Storm Surge
          </button>
          <button
            onClick={loadDashboard}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-medium text-slate-300 transition hover:border-cyan-400/40 hover:text-white"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {simMessage && (
        <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-4 py-2.5 text-xs text-cyan-200">
          {simMessage}
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Monitored Locations"
          value={kpis.total_locations}
          subtitle={`${kpis.normal_locations} Normal • ${kpis.attention_locations} Moderate • ${kpis.high_risk_locations} High`}
          icon={MapPin}
          accent="cyan"
        />
        <StatCard
          title="Normal vs Attention"
          value={`${kpis.normal_locations} / ${kpis.attention_locations}`}
          subtitle="Healthy drains vs locations needing inspection"
          icon={CheckCircle2}
          accent="emerald"
        />
        <StatCard
          title="High-Risk Locations"
          value={kpis.high_risk_locations}
          subtitle={`${kpis.active_alerts} active alerts • ${kpis.anomalies_active} anomalies`}
          icon={ShieldAlert}
          accent="rose"
        />
        <StatCard
          title="Avg Water & Rainfall"
          value={`${kpis.average_water_level_cm} cm`}
          subtitle={`${kpis.rainfall_condition} (${kpis.average_rainfall_mm} mm/hr avg, ${kpis.peak_rainfall_mm} peak)`}
          icon={Droplets}
          accent="blue"
        />
      </div>

      {/* Health Overview Bar + Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Water & Rainfall Trend */}
        <div className="glass-panel rounded-2xl p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-white">
                Network Water Level & Rainfall Trend
              </h2>
              <p className="text-xs text-slate-400">
                Mean water depth (cm) vs rainfall intensity (mm/hr) across monitored nodes
              </p>
            </div>
            <span className="rounded-lg bg-slate-900/80 border border-slate-700 px-2.5 py-1 text-xs text-cyan-300 font-medium">
              Health Index: {kpis.system_health_index}/100
            </span>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={water_trend}>
                <defs>
                  <linearGradient id="waterGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#22d3ee" stopOpacity={0.45} />
                    <stop offset="95%" stopColor="#22d3ee" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="rainGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="time" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#08142b",
                    borderColor: "#164e63",
                    borderRadius: "12px",
                    fontSize: "12px",
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="avg_water_cm"
                  name="Avg Water Level (cm)"
                  stroke="#22d3ee"
                  strokeWidth={2}
                  fill="url(#waterGrad)"
                />
                <Area
                  type="monotone"
                  dataKey="avg_rainfall_mm"
                  name="Avg Rainfall (mm/hr)"
                  stroke="#60a5fa"
                  strokeWidth={2}
                  fill="url(#rainGrad)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Risk Distribution Pie */}
        <div className="glass-panel rounded-2xl p-5 flex flex-col justify-between">
          <div>
            <h2 className="text-base font-semibold text-white">Overall Drainage Health</h2>
            <p className="text-xs text-slate-400">Distribution by current ML risk tier</p>
          </div>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={risk_distribution}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={52}
                  outerRadius={80}
                  paddingAngle={4}
                >
                  {risk_distribution.map((entry, idx) => (
                    <Cell key={idx} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#08142b",
                    borderColor: "#164e63",
                    borderRadius: "10px",
                    fontSize: "12px",
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="space-y-2">
            {risk_distribution.map((item) => (
              <div key={item.name} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2 text-slate-300">
                  <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: item.color }} />
                  {item.name}
                </div>
                <span className="font-semibold text-white">{item.value} sites</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Zone Risk Chart + Recent Alerts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="glass-panel rounded-2xl p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-white">District Risk Comparison</h2>
              <p className="text-xs text-slate-400">Average flood risk score (0–100) by urban zone</p>
            </div>
            <Gauge className="h-5 w-5 text-cyan-400" />
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={zone_summary} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" domain={[0, 100]} stroke="#94a3b8" fontSize={11} />
                <YAxis type="category" dataKey="zone" stroke="#cbd5e1" fontSize={11} width={110} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#08142b",
                    borderColor: "#164e63",
                    borderRadius: "10px",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="avg_risk" name="Avg Risk Score" radius={[0, 6, 6, 0]} fill="#14b8a6" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Recent Alerts */}
        <div className="glass-panel rounded-2xl p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-white">Recent Alerts</h2>
              <p className="text-xs text-slate-400">Automated threshold, surge & anomaly triggers</p>
            </div>
            <Link to="/alerts" className="text-xs font-semibold text-cyan-300 hover:underline">
              Manage All →
            </Link>
          </div>

          <div className="space-y-2.5 max-h-64 overflow-y-auto pr-1">
            {recent_alerts.length === 0 ? (
              <p className="text-sm text-slate-400 py-8 text-center">No alerts recorded.</p>
            ) : (
              recent_alerts.map((alert) => (
                <div
                  key={alert.id}
                  className="rounded-xl border border-slate-800 bg-slate-900/70 p-3 flex items-start justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-xs font-bold text-cyan-300">{alert.location_code}</span>
                      <span className="text-xs font-medium text-white truncate">
                        {alert.location_name}
                      </span>
                      <RiskBadge level={alert.severity} />
                    </div>
                    <p className="mt-1 text-xs text-slate-300 line-clamp-2">{alert.reason}</p>
                  </div>
                  <StatusBadge status={alert.status} />
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Priority Inspection Table */}
      <div className="glass-panel rounded-2xl p-5">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mb-4">
          <div>
            <h2 className="text-base font-semibold text-white">Top Inspection Priorities</h2>
            <p className="text-xs text-slate-400">
              Ranked by AI composite risk score (simulated telemetry + Scikit-learn anomaly detection)
            </p>
          </div>
          <Link to="/risk" className="text-xs font-semibold text-cyan-300 hover:underline">
            Open AI Risk Studio →
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400 uppercase">
                <th className="py-2.5 pr-4">Location</th>
                <th className="py-2.5 pr-4">Zone</th>
                <th className="py-2.5 pr-4">Water Level</th>
                <th className="py-2.5 pr-4">Rainfall</th>
                <th className="py-2.5 pr-4">Blockage</th>
                <th className="py-2.5 pr-4">Risk Score</th>
                <th className="py-2.5">Sensor</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {top_risk_locations.map((loc) => (
                <tr key={loc.id} className="hover:bg-slate-800/35">
                  <td className="py-3 pr-4">
                    <div className="font-semibold text-white">{loc.name}</div>
                    <div className="text-[11px] text-cyan-300">{loc.code}</div>
                  </td>
                  <td className="py-3 pr-4 text-slate-300">{loc.zone}</td>
                  <td className="py-3 pr-4 font-medium text-white">{loc.water_level_cm} cm</td>
                  <td className="py-3 pr-4 text-slate-300">{loc.rainfall_mm} mm/hr</td>
                  <td className="py-3 pr-4">
                    <StatusBadge status={loc.blockage_status} />
                  </td>
                  <td className="py-3 pr-4">
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-white">{loc.risk_score}</span>
                      <RiskBadge level={loc.risk_level} />
                    </div>
                  </td>
                  <td className="py-3">
                    <StatusBadge status={loc.anomaly_detected ? "Anomaly" : loc.sensor_status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
