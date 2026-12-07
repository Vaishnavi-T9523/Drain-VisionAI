from dataclasses import dataclass
from typing import List, Optional
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


SIMULATION_DISCLAIMER = (
    "Simulated Prototype Risk Estimate: Computed from synthetic IoT sensor telemetry "
    "and an explainable Scikit-learn anomaly + weighted scoring pipeline. Not a "
    "validated hydrological or meteorological flood forecast."
)


@dataclass
class RiskResult:
    risk_score: float
    risk_level: str
    inspection_priority: str
    recommended_action: str
    anomaly_detected: bool
    anomaly_score: float
    contributing_factors: List[dict]
    model_info: str
    simulation_disclaimer: str


class FloodRiskEngine:
    """
    Transparent, explainable flood risk scoring + Scikit-learn IsolationForest
    anomaly detection trained on baseline urban drainage operating regimes.
    """

    def __init__(self) -> None:
        self.scaler = StandardScaler()
        self.anomaly_detector = IsolationForest(
            n_estimators=120,
            contamination=0.07,
            random_state=42,
        )
        self._fit_baseline_model()

    def _fit_baseline_model(self) -> None:
        rng = np.random.default_rng(42)
        n_samples = 600
        # Normal operating regime: [fill_ratio, rainfall_mm_hr, delta_cm, blockage_score, hist_dev_cm]
        fill_ratio = np.clip(rng.normal(0.28, 0.11, n_samples), 0.05, 0.68)
        rainfall = np.clip(rng.gamma(2.0, 5.5, n_samples), 0.0, 42.0)
        delta_cm = rng.normal(0.4, 2.2, n_samples)
        blockage = np.clip(rng.normal(18.0, 11.0, n_samples), 0.0, 55.0)
        hist_dev = rng.normal(0.0, 6.0, n_samples)

        X_train = np.column_stack([fill_ratio, rainfall, delta_cm, blockage, hist_dev])
        X_scaled = self.scaler.fit_transform(X_train)
        self.anomaly_detector.fit(X_scaled)

    def evaluate(
        self,
        water_level_cm: float,
        drain_depth_cm: float,
        rainfall_mm_hr: float,
        recent_delta_cm: float,
        blockage_score: float,
        historical_avg_level_cm: float,
        warning_threshold_cm: Optional[float] = None,
        critical_threshold_cm: Optional[float] = None,
        sensor_status: str = "Online",
    ) -> RiskResult:
        depth = max(drain_depth_cm, 30.0)
        warn_cm = warning_threshold_cm if warning_threshold_cm is not None else depth * 0.58
        crit_cm = critical_threshold_cm if critical_threshold_cm is not None else depth * 0.78

        fill_ratio = float(np.clip(water_level_cm / depth, 0.0, 1.3))
        hist_dev_cm = water_level_cm - historical_avg_level_cm

        # 1. Water Level Component (0 - 36 pts)
        if water_level_cm >= crit_cm:
            water_pts = 30.0 + min(6.0, ((water_level_cm - crit_cm) / max(depth - crit_cm, 15.0)) * 6.0)
            water_detail = (
                f"Water level ({water_level_cm:.1f} cm) exceeds critical threshold ({crit_cm:.1f} cm; "
                f"{fill_ratio * 100:.0f}% of drain depth)."
            )
        elif water_level_cm >= warn_cm:
            ratio_between = (water_level_cm - warn_cm) / max(crit_cm - warn_cm, 10.0)
            water_pts = 18.0 + ratio_between * 12.0
            water_detail = (
                f"Water level ({water_level_cm:.1f} cm) is above warning threshold ({warn_cm:.1f} cm)."
            )
        else:
            water_pts = min(18.0, (water_level_cm / max(warn_cm, 10.0)) * 18.0)
            water_detail = (
                f"Water level ({water_level_cm:.1f} cm) is within normal capacity ({fill_ratio * 100:.0f}% full)."
            )

        # 2. Rainfall Intensity Component (0 - 22 pts)
        rain_pts = float(np.clip((rainfall_mm_hr / 75.0) * 22.0, 0.0, 22.0))
        if rainfall_mm_hr >= 50:
            rain_detail = f"Heavy rainfall intensity ({rainfall_mm_hr:.1f} mm/hr) increasing runoff load."
        elif rainfall_mm_hr >= 20:
            rain_detail = f"Moderate rainfall ({rainfall_mm_hr:.1f} mm/hr) contributing steady inflow."
        else:
            rain_detail = f"Light or dry rainfall conditions ({rainfall_mm_hr:.1f} mm/hr)."

        # 3. Rapid Water-Level Rise Component (0 - 18 pts)
        positive_delta = max(0.0, recent_delta_cm)
        surge_pts = float(np.clip((positive_delta / 18.0) * 18.0, 0.0, 18.0))
        if recent_delta_cm >= 8.0:
            surge_detail = f"Rapid water-level surge (+{recent_delta_cm:.1f} cm/cycle) detected."
        elif recent_delta_cm >= 3.0:
            surge_detail = f"Rising water trend (+{recent_delta_cm:.1f} cm/cycle)."
        elif recent_delta_cm <= -3.0:
            surge_detail = f"Receding water level ({recent_delta_cm:.1f} cm/cycle) relieving pressure."
        else:
            surge_detail = f"Stable short-term water level trend ({recent_delta_cm:+.1f} cm/cycle)."

        # 4. Blockage Indicator Component (0 - 18 pts)
        blockage_pts = float(np.clip((blockage_score / 100.0) * 18.0, 0.0, 18.0))
        if blockage_score >= 65:
            blockage_detail = f"Severe blockage indicators ({blockage_score:.0f}/100) restricting outflow."
        elif blockage_score >= 35:
            blockage_detail = f"Partial debris/silt blockage indicators ({blockage_score:.0f}/100)."
        else:
            blockage_detail = f"Minimal blockage resistance ({blockage_score:.0f}/100)."

        # 5. Historical Deviation & Scikit-learn IsolationForest Anomaly (0 - 10 pts)
        features = np.array([[fill_ratio, rainfall_mm_hr, recent_delta_cm, blockage_score, hist_dev_cm]])
        scaled = self.scaler.transform(features)
        raw_decision = float(self.anomaly_detector.decision_function(scaled)[0])
        is_outlier = int(self.anomaly_detector.predict(scaled)[0]) == -1
        # Convert decision_function (negative = more anomalous) to a 0..1 anomaly index
        anomaly_index = float(np.clip(0.5 - raw_decision * 1.8, 0.0, 1.0))

        anomaly_detected = bool(is_outlier or sensor_status == "Anomaly" or abs(recent_delta_cm) >= 14.0)
        hist_pts = float(np.clip((max(0.0, hist_dev_cm) / 45.0) * 5.0, 0.0, 5.0))
        if anomaly_detected:
            hist_pts += 5.0
            anomaly_detail = (
                f"IsolationForest flagged statistical anomaly (score {anomaly_index:.2f}); "
                f"deviation from historical mean is {hist_dev_cm:+.1f} cm."
            )
        else:
            anomaly_detail = (
                f"Within learned multivariate baseline (anomaly index {anomaly_index:.2f}, "
                f"historical delta {hist_dev_cm:+.1f} cm)."
            )

        total_score = float(np.clip(round(water_pts + rain_pts + surge_pts + blockage_pts + hist_pts, 1), 0.0, 100.0))

        if total_score >= 70.0:
            risk_level = "High"
            priority = "P1 - Urgent Inspection (Immediate Dispatch)"
            action = (
                "Dispatch field crew immediately for physical grate clearance, pump readiness check, "
                "and traffic safety advisory."
            )
        elif total_score >= 40.0:
            risk_level = "Medium"
            priority = "P2 - Scheduled Inspection (Within 24 Hours)"
            action = (
                "Schedule maintenance inspection within 24 hours; verify debris accumulation "
                "and monitor rainfall trend closely."
            )
        else:
            risk_level = "Low"
            priority = "P3 - Routine Monitoring (7-Day Cycle)"
            action = "Continue automated telemetry monitoring under standard routine inspection schedule."

        factors = [
            {"factor": "Water Level vs Threshold", "impact_points": round(water_pts, 1), "detail": water_detail},
            {"factor": "Rainfall Intensity", "impact_points": round(rain_pts, 1), "detail": rain_detail},
            {"factor": "Water-Level Rate of Change", "impact_points": round(surge_pts, 1), "detail": surge_detail},
            {"factor": "Blockage Indicators", "impact_points": round(blockage_pts, 1), "detail": blockage_detail},
            {"factor": "Historical & ML Anomaly Check", "impact_points": round(hist_pts, 1), "detail": anomaly_detail},
        ]

        return RiskResult(
            risk_score=total_score,
            risk_level=risk_level,
            inspection_priority=priority,
            recommended_action=action,
            anomaly_detected=anomaly_detected,
            anomaly_score=round(anomaly_index, 3),
            contributing_factors=factors,
            model_info="Explainable Weighted Scorer + Scikit-learn IsolationForest (120 trees)",
            simulation_disclaimer=SIMULATION_DISCLAIMER,
        )


risk_engine = FloodRiskEngine()
