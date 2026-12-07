import React, { useEffect, useRef, useState } from "react";
import {
  Activity,
  CloudRain,
  Play,
  Pause,
  ShieldCheck,
  Waves,
  Zap,
} from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import { StatusBadge } from "../components/RiskBadge";
import LoadingSpinner from "../components/LoadingSpinner";

export default function SensorMonitorPage() {
  const [locations, setLocations] = useState([]);
  const [selectedLocId, setSelectedLocId] = useState("");
  const [history, setHistory] = useState([]);
  const [recentReadings, setRecentReadings] = useState([]);
  const [scenario, setScenario] = useState("normal");
  const [intensity, setIntensity] = useState(1.0);
  const [autoSim, setAutoSim] = useState(false);
  const [simStatus, setSimStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const timerRef = useRef(null);

  const loadData = async (locId = selectedLocId) => {
    try {
      const locs = await api.getLocations();
      setLocations(locs);
      const targetId = locId || (locs[0]?.id ? String(locs[0].id) : "");
      if (!selectedLocId && targetId) setSelectedLocId(targetId);

      const [hist, latest] = await Promise.all([
        targetId ? api.getLocationHistory(targetId, 25) : Promise.resolve([]),
        api.getSensorReadings(null, 30),
      ]);
      setHistory(
        hist.map((h) => ({
          ...h,
          timeLabel: new Date(h.timestamp).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
          }),
        }))
      );
      setRecentReadings(latest);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (selectedLocId) {
      api.getLocationHistory(selectedLocId, 25).then((hist) => {
        setHistory(
          hist.map((h) => ({
            ...h,
            timeLabel: new Date(h.timestamp).toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
            }),
          }))
        );
      });
    }
  }, [selectedLocId]);

  const triggerSimulation = async (overrideScenario = null) => {
    setRunning(true);
    try {
      const res = await api.simulateSensors(
        overrideScenario || scenario,
        Number(intensity),
        null
      );
      setSimStatus(
        `Updated ${res.updated_locations} sensors (${res.scenario}) • ${res.new_alerts_generated} alerts • ${res.anomalies_detected} anomalies`
      );
      await loadData(selectedLocId);
    } finally {
      setRunning(false);
    }
  };

  useEffect(() => {
    if (autoSim) {
      timerRef.current = setInterval(() => {
        triggerSimulation();
      }, 4500);
    } else if (timerRef.current) {
      clearInterval(timerRef.current);
    }
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [autoSim, scenario, intensity, selectedLocId]);

  if (loading) return <LoadingSpinner label="Connecting to simulated IoT sensor array..." />;

  const selectedLocation = locations.find((l) => String(l.id) === String(selectedLocId));

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Smart Water-Level Sensor Monitoring</h1>
          <p className="text-sm text-slate-400">
            Simulated ultrasonic depth sensors, rainfall intensity gauges, flow rates, and anomaly flags.
          </p>
        </div>

        <button
          onClick={() => setAutoSim((v) => !v)}
          className={`inline-flex items-center gap-2 rounded-xl border px-4 py-2 text-xs font-semibold transition ${
            autoSim
              ? "border-emerald-400/50 bg-emerald-500/20 text-emerald-200"
              : "border-slate-700 bg-slate-900 text-slate-300 hover:border-cyan-400/40"
          }`}
        >
          {autoSim ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
          {autoSim ? "Pause Auto-Simulation (4.5s)" : "Start Live Auto-Simulation"}
        </button>
      </div>

      {/* Simulation Control Panel */}
      <div className="glass-panel rounded-2xl p-5">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 flex-1">
            <div>
              <label className="block text-xs text-slate-400 mb-1.5">Simulation Scenario</label>
              <select
                value={scenario}
                onChange={(e) => setScenario(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white focus:border-cyan-400 focus:outline-none"
              >
                <option value="normal">Normal Hydrological Drift</option>
                <option value="rain_surge">Heavy Storm Rain Surge</option>
                <option value="blockage_buildup">Debris Blockage Buildup</option>
                <option value="sensor_anomaly">Erratic Sensor Anomaly Spike</option>
                <option value="drain_relief">Maintenance Relief / Recession</option>
              </select>
            </div>

            <div>
              <label className="block text-xs text-slate-400 mb-1.5">
                Scenario Intensity ({intensity}x)
              </label>
              <input
                type="range"
                min="0.5"
                max="2.5"
                step="0.25"
                value={intensity}
                onChange={(e) => setIntensity(e.target.value)}
                className="w-full accent-cyan-400 mt-2"
              />
            </div>

            <div>
              <label className="block text-xs text-slate-400 mb-1.5">Inspect Location Trend</label>
              <select
                value={selectedLocId}
                onChange={(e) => setSelectedLocId(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white focus:border-cyan-400 focus:outline-none"
              >
                {locations.map((loc) => (
                  <option key={loc.id} value={loc.id}>
                    {loc.code} — {loc.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => triggerSimulation()}
              disabled={running}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-teal-500 px-4 py-2 text-xs font-bold text-slate-950 transition hover:brightness-110 disabled:opacity-50"
            >
              <Activity className="h-4 w-4" />
              {running ? "Simulating..." : "Run Simulation Step"}
            </button>
            <button
              onClick={() => triggerSimulation("drain_relief")}
              disabled={running}
              className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-500/35 bg-emerald-500/15 px-3 py-2 text-xs font-semibold text-emerald-200 hover:bg-emerald-500/25"
            >
              <ShieldCheck className="h-4 w-4" />
              Clear & Drain Relief
            </button>
          </div>
        </div>

        {simStatus && (
          <p className="mt-3 text-xs text-cyan-300 border-t border-slate-800 pt-2.5">{simStatus}</p>
        )}
      </div>

      {/* Selected Location Live Trend */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="glass-panel rounded-2xl p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-white">
                {selectedLocation ? `${selectedLocation.code}: ${selectedLocation.name}` : "Sensor Trend"}
              </h2>
              <p className="text-xs text-slate-400">
                Historical water level (cm) and rainfall intensity (mm/hr)
              </p>
            </div>
            {selectedLocation && <StatusBadge status={selectedLocation.sensor_status} />}
          </div>

          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={history}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="timeLabel" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#08142b",
                    borderColor: "#164e63",
                    borderRadius: "10px",
                    fontSize: "12px",
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="water_level_cm"
                  name="Water Level (cm)"
                  stroke="#22d3ee"
                  strokeWidth={2.5}
                  dot={{ r: 3 }}
                />
                <Line
                  type="monotone"
                  dataKey="rainfall_mm_hr"
                  name="Rainfall (mm/hr)"
                  stroke="#60a5fa"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Selected Node Snapshot */}
        {selectedLocation && (
          <div className="glass-panel rounded-2xl p-5 space-y-4">
            <h2 className="text-base font-semibold text-white">Selected Node Telemetry</h2>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3">
                <div className="flex items-center gap-1.5 text-slate-400">
                  <Waves className="h-3.5 w-3.5 text-cyan-400" /> Water Level
                </div>
                <p className="mt-1 text-xl font-bold text-white">
                  {selectedLocation.current_water_level_cm} cm
                </p>
                <p className="text-[11px] text-slate-400">
                  Depth: {selectedLocation.drain_depth_cm} cm
                </p>
              </div>
              <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3">
                <div className="flex items-center gap-1.5 text-slate-400">
                  <CloudRain className="h-3.5 w-3.5 text-sky-400" /> Rainfall
                </div>
                <p className="mt-1 text-xl font-bold text-white">
                  {selectedLocation.current_rainfall_mm} mm/hr
                </p>
                <p className="text-[11px] text-slate-400">
                  Threshold: {selectedLocation.rainfall_threshold_mm} mm/hr
                </p>
              </div>
              <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3">
                <span className="text-slate-400 block">Warning / Critical</span>
                <p className="mt-1 font-bold text-amber-300">
                  {selectedLocation.warning_threshold_cm} / {selectedLocation.critical_threshold_cm} cm
                </p>
              </div>
              <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3">
                <span className="text-slate-400 block">Blockage Score</span>
                <p className="mt-1 font-bold text-white">{selectedLocation.blockage_score} / 100</p>
              </div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Sensor Health</span>
                <StatusBadge status={selectedLocation.sensor_status} />
              </div>
              <p className="mt-2 text-slate-300">{selectedLocation.description}</p>
            </div>
          </div>
        )}
      </div>

      {/* Live Sensor Stream Table */}
      <div className="glass-panel rounded-2xl p-5">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-base font-semibold text-white flex items-center gap-2">
            <Zap className="h-4 w-4 text-cyan-400" />
            Latest Sensor Telemetry Feed
          </h2>
          <span className="text-xs text-slate-400">Most recent {recentReadings.length} packets</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400 uppercase">
                <th className="py-2 pr-4">Location</th>
                <th className="py-2 pr-4">Water Level</th>
                <th className="py-2 pr-4">Delta</th>
                <th className="py-2 pr-4">Rainfall</th>
                <th className="py-2 pr-4">Flow Rate</th>
                <th className="py-2 pr-4">Anomaly</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2">Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {recentReadings.slice(0, 15).map((r) => (
                <tr key={r.id} className="hover:bg-slate-800/35">
                  <td className="py-2.5 pr-4">
                    <span className="font-semibold text-cyan-300">{r.location_code}</span>{" "}
                    <span className="text-slate-200">{r.location_name}</span>
                  </td>
                  <td className="py-2.5 pr-4 font-bold text-white">{r.water_level_cm} cm</td>
                  <td
                    className={`py-2.5 pr-4 font-semibold ${
                      r.water_level_delta_cm >= 8
                        ? "text-rose-300"
                        : r.water_level_delta_cm > 0
                        ? "text-amber-300"
                        : "text-emerald-300"
                    }`}
                  >
                    {r.water_level_delta_cm > 0 ? `+${r.water_level_delta_cm}` : r.water_level_delta_cm} cm
                  </td>
                  <td className="py-2.5 pr-4 text-slate-300">{r.rainfall_mm_hr} mm/hr</td>
                  <td className="py-2.5 pr-4 text-slate-300">{r.flow_rate_lps} L/s</td>
                  <td className="py-2.5 pr-4">
                    {r.is_anomaly ? (
                      <span className="rounded bg-rose-500/20 px-2 py-0.5 text-[11px] font-semibold text-rose-300">
                        Anomaly ({r.anomaly_score})
                      </span>
                    ) : (
                      <span className="text-slate-400">Normal ({r.anomaly_score})</span>
                    )}
                  </td>
                  <td className="py-2.5 pr-4">
                    <StatusBadge status={r.sensor_status} />
                  </td>
                  <td className="py-2.5 text-slate-400">
                    {new Date(r.timestamp).toLocaleTimeString()}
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
