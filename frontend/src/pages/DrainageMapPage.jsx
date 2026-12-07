import React, { useEffect, useState } from "react";
import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { RefreshCw } from "lucide-react";
import { api } from "../api/client";
import { RiskBadge } from "../components/RiskBadge";
import LoadingSpinner from "../components/LoadingSpinner";

function markerColor(riskLevel) {
  if (riskLevel === "High") return "#ef4444";
  if (riskLevel === "Medium") return "#f59e0b";
  return "#10b981";
}

export default function DrainageMapPage() {
  const [locations, setLocations] = useState([]);
  const [filter, setFilter] = useState("All");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchLocations = async () => {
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
    fetchLocations();
  }, []);

  if (loading) return <LoadingSpinner label="Loading interactive drainage map..." />;

  const filtered =
    filter === "All" ? locations : locations.filter((l) => l.risk_level === filter);

  const center =
    locations.length > 0
      ? [
          locations.reduce((a, b) => a + b.latitude, 0) / locations.length,
          locations.reduce((a, b) => a + b.longitude, 0) / locations.length,
        ]
      : [12.9716, 77.5946];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Interactive Drainage Map</h1>
          <p className="text-sm text-slate-400">
            Click any drainage marker to inspect live water levels, rainfall, risk score, and actions.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {["All", "Low", "Medium", "High"].map((tier) => (
            <button
              key={tier}
              onClick={() => setFilter(tier)}
              className={`rounded-xl px-3 py-1.5 text-xs font-semibold border transition ${
                filter === tier
                  ? "border-cyan-400 bg-cyan-500/20 text-cyan-200"
                  : "border-slate-700 bg-slate-900 text-slate-300 hover:border-slate-500"
              }`}
            >
              {tier === "All" ? `All (${locations.length})` : `${tier} Risk`}
            </button>
          ))}
          <button
            onClick={fetchLocations}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-300 hover:text-white"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      {/* Legend */}
      <div className="glass-panel rounded-2xl px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex flex-wrap items-center gap-5">
          <span className="flex items-center gap-2 text-slate-200">
            <span className="h-3 w-3 rounded-full bg-emerald-500 ring-4 ring-emerald-500/20" />
            Green: Normal (Low Risk)
          </span>
          <span className="flex items-center gap-2 text-slate-200">
            <span className="h-3 w-3 rounded-full bg-amber-500 ring-4 ring-amber-500/20" />
            Yellow: Moderate Risk
          </span>
          <span className="flex items-center gap-2 text-slate-200">
            <span className="h-3 w-3 rounded-full bg-rose-500 ring-4 ring-rose-500/20" />
            Red: High Risk
          </span>
        </div>
        <span className="text-slate-400">Demonstration Urban Basin Coordinates</span>
      </div>

      <div className="glass-panel overflow-hidden rounded-2xl p-1.5">
        <div className="h-[540px] w-full overflow-hidden rounded-xl">
          <MapContainer center={center} zoom={13} className="h-full w-full">
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
              url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
            />
            {filtered.map((loc) => {
              const color = markerColor(loc.risk_level);
              return (
                <CircleMarker
                  key={loc.id}
                  center={[loc.latitude, loc.longitude]}
                  radius={loc.risk_level === "High" ? 13 : 10}
                  pathOptions={{
                    color,
                    fillColor: color,
                    fillOpacity: 0.78,
                    weight: 2.5,
                  }}
                >
                  <Popup maxWidth={300}>
                    <div className="space-y-2 p-1 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold text-cyan-300">{loc.code}</span>
                        <RiskBadge level={loc.risk_level} />
                      </div>
                      <p className="text-sm font-bold text-white leading-snug">{loc.name}</p>
                      <div className="grid grid-cols-2 gap-1.5 rounded-lg bg-slate-900/90 p-2 border border-slate-700/60">
                        <div>
                          <span className="text-slate-400 block">Water Level</span>
                          <span className="font-semibold text-white">{loc.current_water_level_cm} cm</span>
                        </div>
                        <div>
                          <span className="text-slate-400 block">Rainfall</span>
                          <span className="font-semibold text-white">{loc.current_rainfall_mm} mm/hr</span>
                        </div>
                        <div>
                          <span className="text-slate-400 block">Risk Score</span>
                          <span className="font-semibold text-white">{loc.risk_score} / 100</span>
                        </div>
                        <div>
                          <span className="text-slate-400 block">Last Update</span>
                          <span className="font-semibold text-slate-200">
                            {new Date(loc.last_updated).toLocaleTimeString()}
                          </span>
                        </div>
                      </div>
                      <div>
                        <span className="font-semibold text-cyan-300 block">Recommended Action:</span>
                        <p className="text-slate-300 mt-0.5">{loc.recommended_action}</p>
                      </div>
                    </div>
                  </Popup>
                </CircleMarker>
              );
            })}
          </MapContainer>
        </div>
      </div>
    </div>
  );
}
