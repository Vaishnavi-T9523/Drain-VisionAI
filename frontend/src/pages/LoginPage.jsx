import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Droplets, KeyRound, ShieldCheck, Sparkles, UserCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
  const [username, setUsername] = useState("demo");
  const [password, setPassword] = useState("drainvision2026");
  const [error, setError] = useState("");
  const { login, demoLogin, loading } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await login(username, password);
      navigate("/");
    } catch (err) {
      setError(err.message || "Login failed");
    }
  };

  const handleDemoAccess = async () => {
    setError("");
    try {
      await demoLogin();
      navigate("/");
    } catch (err) {
      setError(err.message || "Unable to connect to backend API.");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 sm:p-6">
      <div className="grid w-full max-w-5xl grid-cols-1 lg:grid-cols-2 overflow-hidden rounded-3xl border border-cyan-500/20 bg-[#08152d]/95 shadow-2xl">
        {/* Left showcase */}
        <div className="relative flex flex-col justify-between bg-gradient-to-br from-[#0d274d] via-[#091a38] to-[#050d1e] p-8 sm:p-10 border-b lg:border-b-0 lg:border-r border-cyan-500/15">
          <div>
            <div className="inline-flex items-center gap-2.5 rounded-2xl border border-cyan-400/25 bg-cyan-500/10 px-3.5 py-2">
              <Droplets className="h-5 w-5 text-cyan-300" />
              <span className="text-sm font-bold text-white">DrainVision AI</span>
            </div>

            <h1 className="mt-6 text-3xl sm:text-4xl font-extrabold tracking-tight text-white leading-tight">
              Intelligent Urban Drainage & Flood Risk Platform
            </h1>
            <p className="mt-4 text-sm leading-relaxed text-slate-300">
              Monitor urban storm drains in real time, screen surface blockages with OpenCV computer
              vision, detect sensor anomalies with Scikit-learn, and prioritize field inspections
              before street flooding occurs.
            </p>
          </div>

          <div className="mt-8 space-y-3">
            <div className="rounded-2xl border border-cyan-500/20 bg-slate-900/60 p-4">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-300">
                <Sparkles className="h-4 w-4" />
                Hackathon Demo Credentials
              </div>
              <div className="mt-2 grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs text-slate-300">
                <div className="rounded-lg bg-slate-950/60 p-2.5 border border-slate-800">
                  <p className="font-semibold text-white">Demo Operator</p>
                  <p className="text-slate-400">User: <code className="text-cyan-300">demo</code></p>
                  <p className="text-slate-400">Pass: <code className="text-cyan-300">drainvision2026</code></p>
                </div>
                <div className="rounded-lg bg-slate-950/60 p-2.5 border border-slate-800">
                  <p className="font-semibold text-white">Administrator</p>
                  <p className="text-slate-400">User: <code className="text-cyan-300">admin</code></p>
                  <p className="text-slate-400">Pass: <code className="text-cyan-300">admin123</code></p>
                </div>
              </div>
            </div>
            <p className="text-[11px] text-slate-400">
              Software-only prototype using simulated IoT telemetry and bundled sample drainage photos.
            </p>
          </div>
        </div>

        {/* Right sign-in form */}
        <div className="flex flex-col justify-center p-8 sm:p-10">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-teal-300">
            <ShieldCheck className="h-4 w-4" />
            Municipal Operations Access
          </div>
          <h2 className="mt-2 text-2xl font-bold text-white">Sign in to Command Center</h2>
          <p className="mt-1 text-sm text-slate-400">
            Use your operator credentials or enter instantly via Demo Mode.
          </p>

          {error && (
            <div className="mt-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Username</label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                className="w-full rounded-xl border border-slate-700 bg-slate-900/90 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:border-cyan-400 focus:outline-none"
                placeholder="Enter username"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full rounded-xl border border-slate-700 bg-slate-900/90 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:border-cyan-400 focus:outline-none"
                placeholder="Enter password"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-teal-500 px-4 py-2.5 text-sm font-semibold text-slate-950 shadow-lg shadow-cyan-500/20 transition hover:brightness-110 disabled:opacity-60"
            >
              <KeyRound className="h-4 w-4" />
              {loading ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <div className="my-5 flex items-center gap-3">
            <div className="h-px flex-1 bg-slate-800" />
            <span className="text-xs text-slate-500">OR</span>
            <div className="h-px flex-1 bg-slate-800" />
          </div>

          <button
            type="button"
            onClick={handleDemoAccess}
            disabled={loading}
            className="flex w-full items-center justify-center gap-2 rounded-xl border border-cyan-400/40 bg-cyan-500/10 px-4 py-2.5 text-sm font-semibold text-cyan-300 transition hover:bg-cyan-500/20 disabled:opacity-60"
          >
            <UserCheck className="h-4 w-4" />
            One-Click Judge Demo Mode
          </button>
        </div>
      </div>
    </div>
  );
}
