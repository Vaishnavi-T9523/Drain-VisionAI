from datetime import datetime, timezone
from typing import Dict, List, Optional
import random
from sqlalchemy.orm import Session

from ..ml.risk_model import risk_engine
from ..models import Alert, Location, SensorReading


def compute_location_risk(db: Session, loc: Location):
    recent_readings = (
        db.query(SensorReading)
        .filter(SensorReading.location_id == loc.id)
        .order_by(SensorReading.timestamp.desc())
        .limit(12)
        .all()
    )
    if recent_readings:
        latest = recent_readings[0]
        recent_delta = latest.water_level_delta_cm
        hist_avg = sum(r.water_level_cm for r in recent_readings) / len(recent_readings)
    else:
        recent_delta = 0.0
        hist_avg = loc.current_water_level_cm

    return risk_engine.evaluate(
        water_level_cm=loc.current_water_level_cm,
        drain_depth_cm=loc.drain_depth_cm,
        rainfall_mm_hr=loc.current_rainfall_mm,
        recent_delta_cm=recent_delta,
        blockage_score=loc.blockage_score,
        historical_avg_level_cm=hist_avg,
        warning_threshold_cm=loc.warning_threshold_cm,
        critical_threshold_cm=loc.critical_threshold_cm,
        sensor_status=loc.sensor_status,
    )


def maybe_create_alert(
    db: Session,
    loc: Location,
    severity: str,
    category: str,
    reason: str,
    water_level_cm: float,
    risk_score: float,
) -> Optional[Alert]:
    existing = (
        db.query(Alert)
        .filter(
            Alert.location_id == loc.id,
            Alert.category == category,
            Alert.status == "Active",
        )
        .first()
    )
    if existing:
        existing.water_level_cm = round(water_level_cm, 1)
        existing.risk_score = round(risk_score, 1)
        existing.reason = reason
        if severity in ("Critical", "High") and existing.severity not in ("Critical",):
            existing.severity = severity
        return None

    alert = Alert(
        location_id=loc.id,
        severity=severity,
        category=category,
        reason=reason,
        water_level_cm=round(water_level_cm, 1),
        risk_score=round(risk_score, 1),
        status="Active",
        created_at=datetime.now(timezone.utc),
    )
    db.add(alert)
    return alert


def run_simulation_step(
    db: Session,
    scenario: str = "normal",
    intensity: float = 1.0,
    location_id: Optional[int] = None,
) -> Dict:
    query = db.query(Location)
    if location_id is not None:
        query = query.filter(Location.id == location_id)
    locations = query.all()

    now = datetime.now(timezone.utc)
    updated_count = 0
    new_alerts_count = 0
    anomalies_count = 0
    readings_created: List[SensorReading] = []

    for loc in locations:
        prev_level = loc.current_water_level_cm
        prev_rain = loc.current_rainfall_mm
        notes = f"Simulated step ({scenario})"
        sensor_status = "Online"

        if scenario == "rain_surge":
            rain_delta = random.uniform(12.0, 26.0) * intensity
            new_rain = min(145.0, max(15.0, prev_rain + rain_delta))
            blockage_factor = 1.0 + (loc.blockage_score / 100.0) * 0.9
            level_delta = random.uniform(6.0, 15.0) * intensity * blockage_factor
            new_level = min(loc.drain_depth_cm * 1.08, prev_level + level_delta)
        elif scenario == "blockage_buildup":
            loc.blockage_score = round(min(96.0, loc.blockage_score + random.uniform(8.0, 18.0) * intensity), 1)
            loc.blockage_status = (
                "Severe Blockage" if loc.blockage_score >= 65
                else "Partial Blockage" if loc.blockage_score >= 35
                else "Clear"
            )
            new_rain = max(2.0, prev_rain + random.uniform(-2.0, 6.0))
            level_delta = random.uniform(4.0, 11.0) * intensity
            new_level = min(loc.drain_depth_cm * 1.05, prev_level + level_delta)
            notes = f"Blockage buildup simulated (score {loc.blockage_score:.0f}/100)"
        elif scenario == "sensor_anomaly":
            is_target = location_id is not None or random.random() < 0.45
            if is_target:
                spike = random.choice([-1.0, 1.0]) * random.uniform(16.0, 32.0) * intensity
                new_level = float(max(4.0, min(loc.drain_depth_cm * 1.1, prev_level + spike)))
                new_rain = max(0.0, prev_rain + random.uniform(-4.0, 10.0))
                sensor_status = "Anomaly"
                notes = "Simulated erratic ultrasonic sensor jump"
            else:
                new_rain = max(0.0, prev_rain + random.uniform(-3.0, 3.0))
                new_level = max(8.0, prev_level + random.uniform(-2.5, 3.0))
        elif scenario == "drain_relief":
            new_rain = max(0.0, prev_rain - random.uniform(8.0, 18.0) * intensity)
            loc.blockage_score = round(max(6.0, loc.blockage_score - random.uniform(10.0, 22.0) * intensity), 1)
            loc.blockage_status = (
                "Severe Blockage" if loc.blockage_score >= 65
                else "Partial Blockage" if loc.blockage_score >= 35
                else "Clear"
            )
            new_level = max(14.0, prev_level - random.uniform(8.0, 20.0) * intensity)
            notes = "Drainage relief / maintenance clearance simulated"
        else:
            # Normal gentle dynamic fluctuation
            rain_drift = random.uniform(-4.0, 5.5) * intensity
            new_rain = float(max(0.0, min(110.0, prev_rain + rain_drift)))
            runoff_push = (new_rain / 35.0) * (1.0 + loc.blockage_score / 90.0) * 3.5
            natural_drainage = 2.6 * (1.0 - loc.blockage_score / 130.0)
            noise = random.uniform(-2.2, 2.8) * intensity
            new_level = float(max(8.0, min(loc.drain_depth_cm * 1.05, prev_level + runoff_push - natural_drainage + noise)))

        delta_cm = round(new_level - prev_level, 2)
        new_level = round(new_level, 1)
        new_rain = round(new_rain, 1)

        # Flow rate in Liters/sec inversely impacted by blockage
        open_ratio = max(0.15, 1.0 - (loc.blockage_score / 115.0))
        flow_rate = round(max(1.5, (new_level * 0.48 + new_rain * 0.65) * open_ratio), 1)

        loc.current_water_level_cm = new_level
        loc.current_rainfall_mm = new_rain
        loc.sensor_status = sensor_status
        loc.last_updated = now

        # Evaluate ML risk + anomaly detection
        recent_readings = (
            db.query(SensorReading)
            .filter(SensorReading.location_id == loc.id)
            .order_by(SensorReading.timestamp.desc())
            .limit(11)
            .all()
        )
        hist_vals = [r.water_level_cm for r in recent_readings] + [new_level]
        hist_avg = sum(hist_vals) / len(hist_vals)

        risk_res = risk_engine.evaluate(
            water_level_cm=new_level,
            drain_depth_cm=loc.drain_depth_cm,
            rainfall_mm_hr=new_rain,
            recent_delta_cm=delta_cm,
            blockage_score=loc.blockage_score,
            historical_avg_level_cm=hist_avg,
            warning_threshold_cm=loc.warning_threshold_cm,
            critical_threshold_cm=loc.critical_threshold_cm,
            sensor_status=sensor_status,
        )

        if risk_res.anomaly_detected:
            anomalies_count += 1
            if loc.sensor_status == "Online":
                loc.sensor_status = "Anomaly"

        reading = SensorReading(
            location_id=loc.id,
            timestamp=now,
            water_level_cm=new_level,
            rainfall_mm_hr=new_rain,
            flow_rate_lps=flow_rate,
            water_level_delta_cm=delta_cm,
            is_anomaly=risk_res.anomaly_detected,
            anomaly_score=risk_res.anomaly_score,
            sensor_status=loc.sensor_status,
            notes=notes,
        )
        db.add(reading)
        readings_created.append(reading)
        updated_count += 1

        # Trigger Alerts per Module 6 rules
        if new_level >= loc.critical_threshold_cm:
            created = maybe_create_alert(
                db,
                loc,
                severity="Critical",
                category="Threshold Exceeded",
                reason=(
                    f"Water level reached {new_level:.1f} cm, exceeding critical threshold "
                    f"({loc.critical_threshold_cm:.1f} cm)."
                ),
                water_level_cm=new_level,
                risk_score=risk_res.risk_score,
            )
            if created:
                new_alerts_count += 1
        elif new_level >= loc.warning_threshold_cm:
            created = maybe_create_alert(
                db,
                loc,
                severity="Medium",
                category="Threshold Exceeded",
                reason=(
                    f"Water level reached {new_level:.1f} cm, above warning threshold "
                    f"({loc.warning_threshold_cm:.1f} cm)."
                ),
                water_level_cm=new_level,
                risk_score=risk_res.risk_score,
            )
            if created:
                new_alerts_count += 1

        if delta_cm >= 10.0:
            created = maybe_create_alert(
                db,
                loc,
                severity="High",
                category="Sudden Surge",
                reason=f"Sudden water-level increase of +{delta_cm:.1f} cm in a single monitoring cycle.",
                water_level_cm=new_level,
                risk_score=risk_res.risk_score,
            )
            if created:
                new_alerts_count += 1

        if risk_res.anomaly_detected:
            created = maybe_create_alert(
                db,
                loc,
                severity="High" if risk_res.anomaly_score >= 0.7 else "Medium",
                category="Sensor Anomaly",
                reason=(
                    f"IsolationForest detected abnormal telemetry pattern "
                    f"(anomaly score {risk_res.anomaly_score:.2f}, delta {delta_cm:+.1f} cm)."
                ),
                water_level_cm=new_level,
                risk_score=risk_res.risk_score,
            )
            if created:
                new_alerts_count += 1

        if risk_res.risk_level == "High":
            created = maybe_create_alert(
                db,
                loc,
                severity="High",
                category="High Flood Risk",
                reason=(
                    f"Composite flood risk score reached {risk_res.risk_score:.1f}/100 "
                    f"(rainfall {new_rain:.1f} mm/hr, blockage {loc.blockage_score:.0f}/100)."
                ),
                water_level_cm=new_level,
                risk_score=risk_res.risk_score,
            )
            if created:
                new_alerts_count += 1

    db.commit()

    return {
        "scenario": scenario,
        "intensity": intensity,
        "updated_locations": updated_count,
        "new_alerts_generated": new_alerts_count,
        "anomalies_detected": anomalies_count,
        "timestamp": now.isoformat(),
    }
