import React, { useEffect, useRef, useState } from "react";
import { AlertCircle, Camera, CheckCircle2, Info, Sparkles, Upload } from "lucide-react";
import { api } from "../api/client";
import LoadingSpinner from "../components/LoadingSpinner";

export default function ImageAnalysisPage() {
  const [samples, setSamples] = useState([]);
  const [locations, setLocations] = useState([]);
  const [history, setHistory] = useState([]);
  const [selectedLocId, setSelectedLocId] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [analysis, setAnalysis] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");
  const [dragActive, setDragActive] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const resultRef = useRef(null);

  useEffect(() => {
    Promise.all([api.getSampleImages(), api.getLocations(), api.getVisionHistory()])
      .then(([s, locs, hist]) => {
        setSamples(s);
        setLocations(locs);
        setHistory(hist);
        if (hist.length > 0) {
          setAnalysis(hist[0]);
        }
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const scrollToResult = () => {
    setTimeout(() => {
      resultRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }, 80);
  };

  const runUploadAnalysis = async (file) => {
    if (!file) return;
    setError("");
    setStatusMessage("");
    const ext = file.name.split(".").pop()?.toLowerCase();
    if (!["jpg", "jpeg", "png"].includes(ext || "")) {
      setError("Only JPG, JPEG, and PNG images are accepted.");
      return;
    }

    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setAnalyzing(true);
    try {
      const res = await api.analyzeUploadedImage(
        file,
        selectedLocId ? Number(selectedLocId) : null
      );
      setAnalysis(res);
      setHistory((prev) => [res, ...prev.slice(0, 9)]);
      setStatusMessage(
        `Analysis complete for "${res.filename}": ${res.visual_condition} (${res.blockage_severity_score}/100).`
      );
      scrollToResult();
    } catch (err) {
      setError(err.message);
    } finally {
      setAnalyzing(false);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    runUploadAnalysis(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer.files?.[0];
    if (file) runUploadAnalysis(file);
  };

  const handleAnalyzeUpload = () => {
    if (selectedFile) runUploadAnalysis(selectedFile);
  };

  const handleAnalyzeSample = async (filename) => {
    setAnalyzing(true);
    setError("");
    setStatusMessage("");
    setSelectedFile(null);
    setPreviewUrl("");
    try {
      const res = await api.analyzeSampleImage(
        filename,
        selectedLocId ? Number(selectedLocId) : null
      );
      setAnalysis(res);
      setHistory((prev) => [res, ...prev.slice(0, 9)]);
      setStatusMessage(
        `Sample analysis complete for "${res.filename}": ${res.visual_condition} (${res.blockage_severity_score}/100).`
      );
      scrollToResult();
    } catch (err) {
      setError(err.message);
    } finally {
      setAnalyzing(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading AI Vision inspection tools..." />;

  const displayedImageSrc = previewUrl && selectedFile ? previewUrl : analysis?.image_url;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">AI Drainage Image Analysis</h1>
        <p className="text-sm text-slate-400">
          Upload drainage photographs (JPG, JPEG, PNG) or test bundled demonstration images with
          live OpenCV edge, texture, and HSV debris screening.
        </p>
      </div>

      {/* Honest prototype disclosure */}
      <div className="rounded-2xl border border-cyan-500/30 bg-cyan-500/10 p-4 flex items-start gap-3">
        <Info className="h-5 w-5 text-cyan-300 shrink-0 mt-0.5" />
        <div className="text-xs text-slate-200 leading-relaxed">
          <span className="font-semibold text-cyan-300">Transparent Prototype CV Notice: </span>
          This module executes real-time OpenCV visual feature extraction (Canny edge clutter,
          Laplacian texture variance, HSV organic/plastic debris & standing-water segmentation).
          Because no domain-trained municipal drain CNN/YOLO classifier is bundled in this offline
          open-source prototype, calibrated confidence percentages are intentionally omitted.
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Upload + Sample Controls */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="glass-panel rounded-2xl p-5 space-y-4">
          <h2 className="text-base font-semibold text-white flex items-center gap-2">
            <Upload className="h-4 w-4 text-cyan-400" />
            Upload Drainage Photo
          </h2>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">
              Optional: Link Inspection to Location
            </label>
            <select
              value={selectedLocId}
              onChange={(e) => setSelectedLocId(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white focus:border-cyan-400 focus:outline-none"
            >
              <option value="">Standalone Image Inspection</option>
              {locations.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.code} — {l.name}
                </option>
              ))}
            </select>
          </div>

          <label
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            className={`flex flex-col items-center justify-center rounded-2xl border-2 border-dashed p-6 text-center cursor-pointer transition ${
              dragActive
                ? "border-cyan-400 bg-cyan-500/15"
                : "border-cyan-500/30 bg-slate-900/60 hover:border-cyan-400/60"
            }`}
          >
            <Camera className="h-8 w-8 text-cyan-400 mb-2" />
            <span className="text-xs font-semibold text-white">
              {selectedFile ? selectedFile.name : "Choose or drop JPG, JPEG, or PNG image"}
            </span>
            <span className="text-[11px] text-slate-400 mt-1">
              Auto-analyzes immediately on upload • Max 10 MB
            </span>
            <input
              type="file"
              accept=".jpg,.jpeg,.png,image/jpeg,image/png"
              onChange={handleFileChange}
              className="hidden"
            />
          </label>

          {statusMessage && (
            <div className="rounded-xl border border-emerald-500/35 bg-emerald-500/10 p-2.5 text-xs text-emerald-200 flex items-start gap-2">
              <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
              <span>{statusMessage}</span>
            </div>
          )}

          <button
            onClick={handleAnalyzeUpload}
            disabled={!selectedFile || analyzing}
            className="w-full rounded-xl bg-gradient-to-r from-cyan-500 to-teal-500 py-2.5 text-xs font-bold text-slate-950 transition hover:brightness-110 disabled:opacity-40"
          >
            {analyzing ? "Running OpenCV Analysis..." : "Re-analyze Uploaded Image"}
          </button>
        </div>

        {/* Sample Demonstration Gallery */}
        <div className="glass-panel rounded-2xl p-5 lg:col-span-2">
          <h2 className="text-base font-semibold text-white flex items-center gap-2 mb-3">
            <Sparkles className="h-4 w-4 text-teal-400" />
            Bundled Sample Drainage Images (Click to Analyze)
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
            {samples.map((s) => (
              <button
                key={s.filename}
                onClick={() => handleAnalyzeSample(s.filename)}
                disabled={analyzing}
                className="group overflow-hidden rounded-xl border border-slate-700/80 bg-slate-900/80 text-left transition hover:border-cyan-400/50"
              >
                <div className="aspect-[4/3] overflow-hidden bg-slate-950">
                  <img
                    src={s.image_url}
                    alt={s.label}
                    className="h-full w-full object-cover transition group-hover:scale-105"
                  />
                </div>
                <div className="p-2.5">
                  <p className="text-xs font-semibold text-white line-clamp-1">{s.expected_condition}</p>
                  <p className="text-[10px] text-cyan-300 mt-0.5">{s.filename}</p>
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Side-by-side Result */}
      {analysis && (
        <div ref={resultRef} id="analysis-result" className="glass-panel rounded-2xl p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4 border-b border-slate-800 pb-3">
            <div>
              <h2 className="text-lg font-bold text-white">Side-by-Side Inspection Result</h2>
              <p className="text-xs text-slate-400">
                File: <span className="text-cyan-300">{analysis.filename}</span> •{" "}
                {analysis.is_sample ? "Sample Reference Mode" : "User Upload Screening"}
              </p>
            </div>
            <span
              className={`rounded-full border px-3 py-1 text-xs font-bold ${
                analysis.blockage_severity_score >= 68
                  ? "border-rose-500/40 bg-rose-500/15 text-rose-300"
                  : analysis.blockage_severity_score >= 38
                  ? "border-amber-500/40 bg-amber-500/15 text-amber-300"
                  : "border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
              }`}
            >
              Heuristic Blockage Index: {analysis.blockage_severity_score} / 100
            </span>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2 items-start">
            {/* Image Preview */}
            <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-950">
              {displayedImageSrc && (
                <img
                  src={displayedImageSrc}
                  alt={analysis.filename}
                  className="w-full max-h-[380px] object-contain mx-auto"
                />
              )}
            </div>

            {/* CV Metrics & Explanation */}
            <div className="space-y-4">
              <div>
                <p className="text-xs uppercase tracking-wider text-slate-400">Visual Screening Outcome</p>
                <p className="mt-1 text-xl font-bold text-white">{analysis.visual_condition}</p>
                <p className="mt-1.5 text-xs text-slate-300 leading-relaxed">{analysis.summary}</p>
              </div>

              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-cyan-300 mb-2">
                  Detected Blockage Indicators
                </p>
                <ul className="space-y-1.5">
                  {analysis.blockage_indicators.map((ind, i) => (
                    <li key={i} className="flex items-start gap-2 text-xs text-slate-200">
                      <CheckCircle2 className="h-4 w-4 text-teal-400 shrink-0 mt-0.5" />
                      <span>{ind}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                  Live OpenCV Feature Measurements
                </p>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs">
                  {Object.entries(analysis.cv_metrics || {}).map(([k, v]) => (
                    <div key={k} className="rounded-xl border border-slate-800 bg-slate-900/80 p-2.5">
                      <span className="block text-[10px] text-slate-400 uppercase">
                        {k.replaceAll("_", " ")}
                      </span>
                      <span className="font-bold text-white">{v}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-xl border border-amber-500/25 bg-amber-500/10 p-3 text-xs text-amber-100">
                <span className="font-semibold block text-amber-300 mb-0.5">
                  Confidence & Model Transparency
                </span>
                {analysis.confidence_note}
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-900/90 p-3 text-xs">
                <span className="font-semibold text-cyan-300">Recommended Action: </span>
                <span className="text-slate-200">{analysis.recommended_action}</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Recent Inspection History */}
      {history.length > 0 && (
        <div className="glass-panel rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Recent Image Inspections</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {history.slice(0, 6).map((item) => (
              <button
                key={item.id}
                onClick={() => {
                  setSelectedFile(null);
                  setPreviewUrl("");
                  setAnalysis(item);
                }}
                className="flex items-center gap-3 rounded-xl border border-slate-800 bg-slate-900/70 p-2.5 text-left hover:border-cyan-400/40"
              >
                <img
                  src={item.image_url}
                  alt={item.filename}
                  className="h-14 w-16 rounded-lg object-cover bg-slate-950 shrink-0"
                />
                <div className="min-w-0">
                  <p className="text-xs font-semibold text-white truncate">{item.visual_condition}</p>
                  <p className="text-[11px] text-cyan-300 truncate">{item.filename}</p>
                  <p className="text-[10px] text-slate-400">
                    Index: {item.blockage_severity_score}/100
                  </p>
                </div>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
