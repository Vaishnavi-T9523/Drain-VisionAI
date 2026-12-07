const API_BASE = import.meta.env.VITE_API_URL || "";

export function getToken() {
  return localStorage.getItem("drainvision_token");
}

export async function apiRequest(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) message = data.detail;
    } catch {
      // ignore json parse errors
    }
    throw new Error(message);
  }

  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    return res.json();
  }
  return res;
}

export const api = {
  login: (username, password) =>
    apiRequest("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  demoLogin: () =>
    apiRequest("/api/auth/demo-login", {
      method: "POST",
    }),
  getMe: () => apiRequest("/api/auth/me"),
  getDashboard: () => apiRequest("/api/dashboard/summary"),
  getLocations: () => apiRequest("/api/locations"),
  createLocation: (payload) =>
    apiRequest("/api/locations", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateLocation: (id, payload) =>
    apiRequest(`/api/locations/${id}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  deleteLocation: (id) =>
    apiRequest(`/api/locations/${id}`, {
      method: "DELETE",
    }),
  getLocationHistory: (id, limit = 30) =>
    apiRequest(`/api/locations/${id}/history?limit=${limit}`),
  getSensorReadings: (locationId = null, limit = 80) => {
    const params = new URLSearchParams({ limit: String(limit) });
    if (locationId) params.set("location_id", String(locationId));
    return apiRequest(`/api/sensors/readings?${params.toString()}`);
  },
  simulateSensors: (scenario = "normal", intensity = 1.0, locationId = null) =>
    apiRequest("/api/sensors/simulate", {
      method: "POST",
      body: JSON.stringify({ scenario, intensity, location_id: locationId }),
    }),
  getRiskAssessments: () => apiRequest("/api/risk/locations"),
  predictWhatIfRisk: (payload) =>
    apiRequest("/api/risk/predict", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getSampleImages: () => apiRequest("/api/vision/samples"),
  getVisionHistory: () => apiRequest("/api/vision/history"),
  analyzeUploadedImage: (file, locationId = null) => {
    const form = new FormData();
    form.append("file", file);
    if (locationId) form.append("location_id", String(locationId));
    return apiRequest("/api/vision/analyze", {
      method: "POST",
      body: form,
    });
  },
  analyzeSampleImage: (filename, locationId = null) => {
    const form = new FormData();
    form.append("filename", filename);
    if (locationId) form.append("location_id", String(locationId));
    return apiRequest("/api/vision/analyze-sample", {
      method: "POST",
      body: form,
    });
  },
  getAlerts: (status = "All", severity = "All") => {
    const params = new URLSearchParams({ status, severity });
    return apiRequest(`/api/alerts?${params.toString()}`);
  },
  updateAlertStatus: (id, status) =>
    apiRequest(`/api/alerts/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
  getReportPreview: () => apiRequest("/api/reports/preview"),
  downloadReportUrl: (format) => `${API_BASE}/api/reports/download/${format}`,
};
