import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import Layout from "./components/Layout";
import LoginPage from "./pages/LoginPage";
import DashboardPage from "./pages/DashboardPage";
import DrainageMapPage from "./pages/DrainageMapPage";
import ImageAnalysisPage from "./pages/ImageAnalysisPage";
import SensorMonitorPage from "./pages/SensorMonitorPage";
import RiskPredictionPage from "./pages/RiskPredictionPage";
import AlertsPage from "./pages/AlertsPage";
import LocationsPage from "./pages/LocationsPage";
import ReportsPage from "./pages/ReportsPage";
import AboutPage from "./pages/AboutPage";

function ProtectedRoute({ children }) {
  const { user } = useAuth();
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="map" element={<DrainageMapPage />} />
            <Route path="vision" element={<ImageAnalysisPage />} />
            <Route path="sensors" element={<SensorMonitorPage />} />
            <Route path="risk" element={<RiskPredictionPage />} />
            <Route path="alerts" element={<AlertsPage />} />
            <Route path="locations" element={<LocationsPage />} />
            <Route path="reports" element={<ReportsPage />} />
            <Route path="about" element={<AboutPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
