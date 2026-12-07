import React, { useEffect, useState } from "react";
import { Edit2, History, MapPin, Plus, Trash2, X } from "lucide-react";
import { api } from "../api/client";
import { RiskBadge, StatusBadge } from "../components/RiskBadge";
import LoadingSpinner from "../components/LoadingSpinner";

const EMPTY_FORM = {
  code: "",
  name: "",
  zone: "Downtown Core",
  latitude: 12.972,
  longitude: 77.595,
  drain_depth_cm: 150,
  warning_threshold_cm: 85,
  critical_threshold_cm: 115,
  rainfall_threshold_mm: 35,
  blockage_status: "Clear",
  blockage_score: 12,
  sensor_status: "Online",
  current_water_level_cm: 32,
  current_rainfall_mm: 10,
  description: "",
};

export default function LocationsPage() {
  const [locations, setLocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [historyLoc, setHistoryLoc] = useState(null);
  const [historyRows, setHistoryRows] = useState([]);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const loadLocations = async () => {
    try {
      const data = await api.getLocations();
      setLocations(data);
      setError("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLocations();
  }, []);

  const openAdd = () => {
    setEditingId(null);
    setForm({
      ...EMPTY_FORM,
      code: `DRN-${String(locations.length + 1).padStart(3, "0")}`,
    });
    setModalOpen(true);
  };

  const openEdit = (loc) => {
    setEditingId(loc.id);
    setForm({
      code: loc.code,
      name: loc.name,
      zone: loc.zone,
      latitude: loc.latitude,
      longitude: loc.longitude,
      drain_depth_cm: loc.drain_depth_cm,
      warning_threshold_cm: loc.warning_threshold_cm,
      critical_threshold_cm: loc.critical_threshold_cm,
      rainfall_threshold_mm: loc.rainfall_threshold_mm,
      blockage_status: loc.blockage_status,
      blockage_score: loc.blockage_score,
      sensor_status: loc.sensor_status,
      current_water_level_cm: loc.current_water_level_cm,
      current_rainfall_mm: loc.current_rainfall_mm,
      description: loc.description || "",
    });
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      if (editingId) {
        const { code, ...updatePayload } = form;
        await api.updateLocation(editingId, updatePayload);
      } else {
        await api.createLocation(form);
      }
      setModalOpen(false);
      await loadLocations();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (loc) => {
    if (!window.confirm(`Delete ${loc.code} (${loc.name}) and its sensor history?`)) return;
    try {
      await api.deleteLocation(loc.id);
      await loadLocations();
    } catch (err) {
      setError(err.message);
    }
  };

  const openHistory = async (loc) => {
    setHistoryLoc(loc);
    const rows = await api.getLocationHistory(loc.id, 25);
    setHistoryRows(rows.slice().reverse());
  };

  if (loading) return <LoadingSpinner label="Loading drainage location registry..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Location & Threshold Management</h1>
          <p className="text-sm text-slate-400">
            Add, edit, or delete monitored drainage nodes, configure warning thresholds, and inspect
            site history.
          </p>
        </div>

        <button
          onClick={openAdd}
          className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-teal-500 px-4 py-2 text-xs font-bold text-slate-950 shadow-lg shadow-cyan-500/20 hover:brightness-110"
        >
          <Plus className="h-4 w-4" />
          Add Drainage Location
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      <div className="glass-panel rounded-2xl p-5 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-800 text-slate-400 uppercase">
              <th className="py-2.5 pr-4">Node</th>
              <th className="py-2.5 pr-4">Zone</th>
              <th className="py-2.5 pr-4">Thresholds (Warn/Crit)</th>
              <th className="py-2.5 pr-4">Water / Rain</th>
              <th className="py-2.5 pr-4">Risk</th>
              <th className="py-2.5 pr-4">Status</th>
              <th className="py-2.5 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {locations.map((loc) => (
              <tr key={loc.id} className="hover:bg-slate-800/35">
                <td className="py-3 pr-4">
                  <div className="flex items-center gap-2">
                    <MapPin className="h-3.5 w-3.5 text-cyan-400 shrink-0" />
                    <div>
                      <p className="font-semibold text-white">{loc.name}</p>
                      <p className="text-[11px] text-cyan-300">
                        {loc.code} • ({loc.latitude.toFixed(4)}, {loc.longitude.toFixed(4)})
                      </p>
                    </div>
                  </div>
                </td>
                <td className="py-3 pr-4 text-slate-300">{loc.zone}</td>
                <td className="py-3 pr-4 text-slate-300">
                  {loc.warning_threshold_cm} / {loc.critical_threshold_cm} cm
                </td>
                <td className="py-3 pr-4 text-white font-medium">
                  {loc.current_water_level_cm} cm • {loc.current_rainfall_mm} mm/hr
                </td>
                <td className="py-3 pr-4">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-white">{loc.risk_score}</span>
                    <RiskBadge level={loc.risk_level} />
                  </div>
                </td>
                <td className="py-3 pr-4">
                  <StatusBadge status={loc.sensor_status} />
                </td>
                <td className="py-3 text-right">
                  <div className="inline-flex items-center gap-1.5">
                    <button
                      onClick={() => openHistory(loc)}
                      title="View Location History"
                      className="rounded-lg border border-slate-700 bg-slate-900 p-1.5 text-slate-300 hover:border-cyan-400/50 hover:text-cyan-300"
                    >
                      <History className="h-3.5 w-3.5" />
                    </button>
                    <button
                      onClick={() => openEdit(loc)}
                      title="Edit Location & Thresholds"
                      className="rounded-lg border border-slate-700 bg-slate-900 p-1.5 text-slate-300 hover:border-amber-400/50 hover:text-amber-300"
                    >
                      <Edit2 className="h-3.5 w-3.5" />
                    </button>
                    <button
                      onClick={() => handleDelete(loc)}
                      title="Delete Location"
                      className="rounded-lg border border-slate-700 bg-slate-900 p-1.5 text-slate-300 hover:border-rose-400/50 hover:text-rose-300"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Add/Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-sm">
          <div className="glass-panel w-full max-w-2xl rounded-2xl p-6 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3 mb-4">
              <h2 className="text-lg font-bold text-white">
                {editingId ? `Edit ${form.code}` : "Add Monitored Drainage Location"}
              </h2>
              <button
                onClick={() => setModalOpen(false)}
                className="rounded-lg p-1 text-slate-400 hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleSave} className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block text-slate-300 mb-1">Location Code</label>
                <input
                  value={form.code}
                  disabled={Boolean(editingId)}
                  onChange={(e) => setForm({ ...form, code: e.target.value })}
                  required
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white disabled:opacity-60"
                />
              </div>
              <div>
                <label className="block text-slate-300 mb-1">Zone / District</label>
                <input
                  value={form.zone}
                  onChange={(e) => setForm({ ...form, zone: e.target.value })}
                  required
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-slate-300 mb-1">Location Name</label>
                <input
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  required
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-300 mb-1">Latitude</label>
                <input
                  type="number"
                  step="0.0001"
                  value={form.latitude}
                  onChange={(e) => setForm({ ...form, latitude: Number(e.target.value) })}
                  required
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-300 mb-1">Longitude</label>
                <input
                  type="number"
                  step="0.0001"
                  value={form.longitude}
                  onChange={(e) => setForm({ ...form, longitude: Number(e.target.value) })}
                  required
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-300 mb-1">Drain Depth (cm)</label>
                <input
                  type="number"
                  value={form.drain_depth_cm}
                  onChange={(e) => setForm({ ...form, drain_depth_cm: Number(e.target.value) })}
                  required
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-300 mb-1">Warning Threshold (cm)</label>
                <input
                  type="number"
                  value={form.warning_threshold_cm}
                  onChange={(e) => setForm({ ...form, warning_threshold_cm: Number(e.target.value) })}
                  required
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-300 mb-1">Critical Threshold (cm)</label>
                <input
                  type="number"
                  value={form.critical_threshold_cm}
                  onChange={(e) => setForm({ ...form, critical_threshold_cm: Number(e.target.value) })}
                  required
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-300 mb-1">Rainfall Threshold (mm/hr)</label>
                <input
                  type="number"
                  value={form.rainfall_threshold_mm}
                  onChange={(e) => setForm({ ...form, rainfall_threshold_mm: Number(e.target.value) })}
                  required
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-300 mb-1">Current Water Level (cm)</label>
                <input
                  type="number"
                  step="0.1"
                  value={form.current_water_level_cm}
                  onChange={(e) => setForm({ ...form, current_water_level_cm: Number(e.target.value) })}
                  required
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-300 mb-1">Blockage Score (0–100)</label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  value={form.blockage_score}
                  onChange={(e) => {
                    const val = Number(e.target.value);
                    setForm({
                      ...form,
                      blockage_score: val,
                      blockage_status:
                        val >= 65 ? "Severe Blockage" : val >= 35 ? "Partial Blockage" : "Clear",
                    });
                  }}
                  required
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-slate-300 mb-1">Engineering Notes</label>
                <textarea
                  rows={2}
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white"
                />
              </div>

              <div className="sm:col-span-2 flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="rounded-xl border border-slate-700 px-4 py-2 text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-xl bg-gradient-to-r from-cyan-500 to-teal-500 px-5 py-2 font-bold text-slate-950"
                >
                  {saving ? "Saving..." : editingId ? "Save Changes" : "Create Location"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Location History Modal */}
      {historyLoc && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-sm">
          <div className="glass-panel w-full max-w-3xl rounded-2xl p-6 max-h-[85vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3 mb-4">
              <div>
                <h2 className="text-lg font-bold text-white">
                  {historyLoc.code} — {historyLoc.name}
                </h2>
                <p className="text-xs text-slate-400">Recent telemetry readings</p>
              </div>
              <button
                onClick={() => setHistoryLoc(null)}
                className="rounded-lg p-1 text-slate-400 hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400 uppercase">
                    <th className="py-2 pr-3">Timestamp</th>
                    <th className="py-2 pr-3">Water (cm)</th>
                    <th className="py-2 pr-3">Delta</th>
                    <th className="py-2 pr-3">Rain (mm/hr)</th>
                    <th className="py-2 pr-3">Flow (L/s)</th>
                    <th className="py-2">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {historyRows.map((row) => (
                    <tr key={row.id}>
                      <td className="py-2 pr-3 text-slate-300">
                        {new Date(row.timestamp).toLocaleString()}
                      </td>
                      <td className="py-2 pr-3 font-bold text-white">{row.water_level_cm}</td>
                      <td className="py-2 pr-3 text-cyan-300">
                        {row.water_level_delta_cm > 0
                          ? `+${row.water_level_delta_cm}`
                          : row.water_level_delta_cm}
                      </td>
                      <td className="py-2 pr-3 text-slate-300">{row.rainfall_mm_hr}</td>
                      <td className="py-2 pr-3 text-slate-300">{row.flow_rate_lps}</td>
                      <td className="py-2">
                        <StatusBadge status={row.is_anomaly ? "Anomaly" : row.sensor_status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
