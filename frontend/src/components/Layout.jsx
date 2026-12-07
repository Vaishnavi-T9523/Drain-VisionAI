import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  BrainCircuit,
  Camera,
  FileBarChart2,
  Info,
  LayoutDashboard,
  LogOut,
  MapPin,
  Map as MapIcon,
  Menu,
  Droplets,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const NAV_ITEMS = [
  { to: "/", label: "Admin Dashboard", icon: LayoutDashboard },
  { to: "/map", label: "Drainage Map", icon: MapIcon },
  { to: "/vision", label: "Image Analysis", icon: Camera },
  { to: "/sensors", label: "Sensor Monitoring", icon: Activity },
  { to: "/risk", label: "Risk Prediction", icon: BrainCircuit },
  { to: "/alerts", label: "Alert Management", icon: AlertTriangle },
  { to: "/locations", label: "Locations & Thresholds", icon: MapPin },
  { to: "/reports", label: "Reports & Export", icon: FileBarChart2 },
  { to: "/about", label: "About DrainVision", icon: Info },
];

export default function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const navContent = (
    <div className="flex h-full flex-col justify-between">
      <div>
        <div className="flex items-center gap-3 px-4 py-5 border-b border-cyan-500/15">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 to-teal-500 text-slate-950 shadow-lg shadow-cyan-500/20">
            <Droplets className="h-6 w-6 stroke-[2.2]" />
          </div>
          <div>
            <h1 className="text-base font-bold tracking-tight text-white">DrainVision AI</h1>
            <p className="text-[11px] text-cyan-300/80">Urban Flood Intelligence</p>
          </div>
        </div>

        <nav className="mt-4 space-y-1 px-3">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all ${
                    isActive
                      ? "bg-gradient-to-r from-cyan-500/20 to-teal-500/10 text-cyan-300 border border-cyan-400/30 shadow-sm"
                      : "text-slate-300 hover:bg-slate-800/60 hover:text-white border border-transparent"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="p-3 border-t border-cyan-500/15 space-y-2">
        <div className="rounded-xl bg-slate-900/80 border border-cyan-500/15 p-3">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-cyan-300">
              {user?.is_demo ? "Demo Mode Active" : "Operator Session"}
            </span>
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
          </div>
          <p className="mt-1 text-xs font-medium text-white truncate">{user?.full_name || "Judge Demo"}</p>
          <p className="text-[11px] text-slate-400 truncate">{user?.role || "Municipal Operator"}</p>
        </div>

        <button
          onClick={handleLogout}
          className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-700/80 bg-slate-900/70 px-3 py-2 text-xs font-medium text-slate-300 transition hover:border-rose-500/40 hover:text-rose-300"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen text-slate-100">
      {/* Desktop sidebar */}
      <aside className="hidden lg:block lg:w-64 lg:shrink-0 border-r border-cyan-500/15 bg-[#061126]/95 backdrop-blur">
        <div className="sticky top-0 h-screen overflow-y-auto">{navContent}</div>
      </aside>

      {/* Mobile sidebar drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/75 backdrop-blur-sm"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="relative z-10 w-68 max-w-xs bg-[#061126] border-r border-cyan-500/20 h-full overflow-y-auto">
            <button
              onClick={() => setSidebarOpen(false)}
              className="absolute right-3 top-4 rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
            >
              <X className="h-5 w-5" />
            </button>
            {navContent}
          </aside>
        </div>
      )}

      {/* Main area */}
      <div className="flex flex-1 flex-col min-w-0">
        <header className="sticky top-0 z-30 flex items-center justify-between gap-3 border-b border-cyan-500/15 bg-[#061126]/85 px-4 py-3 backdrop-blur-md sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-slate-700/80 p-2 text-slate-300 hover:border-cyan-400/40 hover:text-white lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <p className="text-xs font-medium text-cyan-300/90">
                Municipal Drainage Telemetry & Flood Risk Platform
              </p>
              <p className="text-[11px] text-slate-400">
                Simulated IoT Prototype • SQLite + Scikit-learn + OpenCV
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="hidden sm:inline-flex items-center gap-1.5 rounded-full border border-cyan-500/25 bg-cyan-500/10 px-3 py-1 text-xs font-medium text-cyan-300">
              <span className="h-1.5 w-1.5 rounded-full bg-cyan-400 animate-pulse" />
              Prototype Telemetry Live
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1600px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
