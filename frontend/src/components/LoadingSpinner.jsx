import React from "react";

export default function LoadingSpinner({ label = "Loading telemetry..." }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-slate-400">
      <div className="h-9 w-9 animate-spin rounded-full border-2 border-cyan-400/25 border-t-cyan-400" />
      <p className="mt-3 text-sm">{label}</p>
    </div>
  );
}
