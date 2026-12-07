from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Alert, Location, SensorReading
from ..services.simulator import compute_location_risk

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary")
def get_dashboard_summary(db: Session = Depends(get_db)):
    locations = db.query(Location).order_by(Location.code.asc()).all()
    alerts = db.query(Alert).order_by(Alert.created_at.desc()).limit(8).all()
    loc_map = {loc.id: loc for loc in locations}

    normal_count = 0
    attention_count = 0
    high_risk_count = 0
    anomaly_count = 0
    total_water = 0.0
    total_rain = 0.0

    location_health = []
    zone_stats = {}

    for loc in locations:
        risk = compute_location_risk(db, loc)
        if risk.risk_level == "High":
            high_risk_count += 1
        elif risk.risk_level == "Medium":
            attention_count += 1
        else:
            normal_count += 1

        if risk.anomaly_detected or loc.sensor_status == "Anomaly":
            anomaly_count += 1

        total_water += loc.current_water_level_cm
        total_rain += loc.current_rainfall_mm

        location_health.append(
            {
                "id": loc.id,
                "code": loc.code,
                "name": loc.name,
                "zone": loc.zone,
                "water_level_cm": loc.current_water_level_cm,
                "rainfall_mm": loc.current_rainfall_mm,
                "blockage_score": loc.blockage_score,
                "blockage_status": loc.blockage_status,
                "risk_score": risk.risk_score,
                "risk_level": risk.risk_level,
                "sensor_status": loc.sensor_status,
                "anomaly_detected": risk.anomaly_detected,
                "recommended_action": risk.recommended_action,
            }
        )

        z = zone_stats.setdefault(loc.zone, {"zone": loc.zone, "count": 0, "avg_risk": 0.0, "avg_water": 0.0})
        z["count"] += 1
        z["avg_risk"] += risk.risk_score
        z["avg_water"] += loc.current_water_level_cm

    total_locs = len(locations)
    avg_water = round(total_water / max(total_locs, 1), 1)
    avg_rain = round(total_rain / max(total_locs, 1), 1)
    max_rain = round(max((loc.current_rainfall_mm for loc in locations), default=0.0), 1)

    if avg_rain >= 45:
        rainfall_condition = "Heavy Storm"
    elif avg_rain >= 25:
        rainfall_condition = "Moderate Rain"
    elif avg_rain >= 8:
        rainfall_condition = "Light Showers"
    else:
        rainfall_condition = "Dry / Trace"

    zone_summary = [
        {
            "zone": z["zone"],
            "locations": z["count"],
            "avg_risk": round(z["avg_risk"] / z["count"], 1),
            "avg_water_cm": round(z["avg_water"] / z["count"], 1),
        }
        for z in zone_stats.values()
    ]

    # Build time-series trend aggregated across recent timestamps
    recent_readings = (
        db.query(SensorReading)
        .order_by(SensorReading.timestamp.desc())
        .limit(max(total_locs * 14, 120))
        .all()
    )
    buckets = {}
    for r in reversed(recent_readings):
        label = r.timestamp.strftime("%H:%M")
        b = buckets.setdefault(label, {"time": label, "water_sum": 0.0, "rain_sum": 0.0, "n": 0})
        b["water_sum"] += r.water_level_cm
        b["rain_sum"] += r.rainfall_mm_hr
        b["n"] += 1

    water_trend = [
        {
            "time": b["time"],
            "avg_water_cm": round(b["water_sum"] / b["n"], 1),
            "avg_rainfall_mm": round(b["rain_sum"] / b["n"], 1),
        }
        for b in list(buckets.values())[-14:]
    ]

    active_alerts_count = db.query(Alert).filter(Alert.status == "Active").count()
    health_index = round(
        max(0.0, min(100.0, 100.0 - (sum(x["risk_score"] for x in location_health) / max(total_locs, 1)))),
        1,
    )

    recent_alerts = [
        {
            "id": a.id,
            "location_id": a.location_id,
            "location_code": loc_map[a.location_id].code if a.location_id in loc_map else f"LOC-{a.location_id}",
            "location_name": loc_map[a.location_id].name if a.location_id in loc_map else "Unknown",
            "severity": a.severity,
            "category": a.category,
            "reason": a.reason,
            "status": a.status,
            "risk_score": a.risk_score,
            "created_at": a.created_at.isoformat(),
        }
        for a in alerts
    ]

    return {
        "kpis": {
            "total_locations": total_locs,
            "normal_locations": normal_count,
            "attention_locations": attention_count,
            "high_risk_locations": high_risk_count,
            "average_water_level_cm": avg_water,
            "average_rainfall_mm": avg_rain,
            "peak_rainfall_mm": max_rain,
            "rainfall_condition": rainfall_condition,
            "active_alerts": active_alerts_count,
            "anomalies_active": anomaly_count,
            "system_health_index": health_index,
        },
        "risk_distribution": [
            {"name": "Normal (Low)", "value": normal_count, "color": "#10b981"},
            {"name": "Moderate Risk", "value": attention_count, "color": "#f59e0b"},
            {"name": "High Risk", "value": high_risk_count, "color": "#ef4444"},
        ],
        "water_trend": water_trend,
        "zone_summary": zone_summary,
        "top_risk_locations": sorted(location_health, key=lambda x: x["risk_score"], reverse=True)[:6],
        "recent_alerts": recent_alerts,
    }
