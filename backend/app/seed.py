from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import random
from sqlalchemy.orm import Session

from .auth import hash_password
from .ml.vision_model import analyze_drainage_image
from .models import Alert, ImageAnalysis, Location, SensorReading, User
from .services.sample_assets import ensure_sample_drain_images


SEED_LOCATIONS = [
    {
        "code": "DRN-001",
        "name": "Central Market Underpass Drain",
        "zone": "Downtown Core",
        "latitude": 12.9756,
        "longitude": 77.5929,
        "drain_depth_cm": 150.0,
        "warning_threshold_cm": 85.0,
        "critical_threshold_cm": 115.0,
        "rainfall_threshold_mm": 35.0,
        "blockage_status": "Severe Blockage",
        "blockage_score": 74.0,
        "sensor_status": "Online",
        "current_water_level_cm": 121.5,
        "current_rainfall_mm": 54.0,
        "description": "High-traffic commercial underpass prone to plastic wrapper and leaf accumulation.",
        "trend": "surge",
    },
    {
        "code": "DRN-002",
        "name": "Civic Plaza Retention Culvert",
        "zone": "Downtown Core",
        "latitude": 12.9792,
        "longitude": 77.5994,
        "drain_depth_cm": 160.0,
        "warning_threshold_cm": 90.0,
        "critical_threshold_cm": 125.0,
        "rainfall_threshold_mm": 40.0,
        "blockage_status": "Clear",
        "blockage_score": 12.0,
        "sensor_status": "Online",
        "current_water_level_cm": 34.0,
        "current_rainfall_mm": 12.5,
        "description": "Primary concrete box culvert serving Civic Plaza pedestrian promenade.",
        "trend": "steady",
    },
    {
        "code": "DRN-003",
        "name": "Railway Junction Siphon Inlet",
        "zone": "Transit District",
        "latitude": 12.9768,
        "longitude": 77.5713,
        "drain_depth_cm": 140.0,
        "warning_threshold_cm": 80.0,
        "critical_threshold_cm": 108.0,
        "rainfall_threshold_mm": 30.0,
        "blockage_status": "Partial Blockage",
        "blockage_score": 52.0,
        "sensor_status": "Online",
        "current_water_level_cm": 91.0,
        "current_rainfall_mm": 44.0,
        "description": "Low-lying rail bridge siphon with rising inflow during peak storm events.",
        "trend": "rising",
    },
    {
        "code": "DRN-004",
        "name": "East Canal Outfall Gate B",
        "zone": "Eastern Basin",
        "latitude": 12.9712,
        "longitude": 77.6198,
        "drain_depth_cm": 180.0,
        "warning_threshold_cm": 105.0,
        "critical_threshold_cm": 140.0,
        "rainfall_threshold_mm": 45.0,
        "blockage_status": "Partial Blockage",
        "blockage_score": 46.0,
        "sensor_status": "Anomaly",
        "current_water_level_cm": 108.0,
        "current_rainfall_mm": 38.5,
        "description": "Major trunk outfall monitored with dual ultrasonic depth sensors.",
        "trend": "anomaly",
    },
    {
        "code": "DRN-005",
        "name": "Hospital Access Curb Inlet",
        "zone": "Medical Corridor",
        "latitude": 12.9634,
        "longitude": 77.5961,
        "drain_depth_cm": 135.0,
        "warning_threshold_cm": 75.0,
        "critical_threshold_cm": 102.0,
        "rainfall_threshold_mm": 30.0,
        "blockage_status": "Clear",
        "blockage_score": 14.0,
        "sensor_status": "Online",
        "current_water_level_cm": 29.5,
        "current_rainfall_mm": 9.0,
        "description": "Critical ambulance corridor inlet prioritized for uninterrupted clearance.",
        "trend": "steady",
    },
    {
        "code": "DRN-006",
        "name": "South Industrial Interceptor",
        "zone": "Industrial Belt",
        "latitude": 12.9532,
        "longitude": 77.5844,
        "drain_depth_cm": 165.0,
        "warning_threshold_cm": 95.0,
        "critical_threshold_cm": 130.0,
        "rainfall_threshold_mm": 40.0,
        "blockage_status": "Severe Blockage",
        "blockage_score": 81.0,
        "sensor_status": "Online",
        "current_water_level_cm": 116.0,
        "current_rainfall_mm": 61.0,
        "description": "Industrial catchment trunk carrying heavy silt and packaging debris.",
        "trend": "surge",
    },
    {
        "code": "DRN-007",
        "name": "Botanical Avenue Storm Grate",
        "zone": "Greenway North",
        "latitude": 12.9875,
        "longitude": 77.5892,
        "drain_depth_cm": 130.0,
        "warning_threshold_cm": 75.0,
        "critical_threshold_cm": 100.0,
        "rainfall_threshold_mm": 35.0,
        "blockage_status": "Partial Blockage",
        "blockage_score": 48.0,
        "sensor_status": "Online",
        "current_water_level_cm": 68.5,
        "current_rainfall_mm": 28.0,
        "description": "Tree-lined avenue subject to seasonal foliage clogging over storm grates.",
        "trend": "rising",
    },
    {
        "code": "DRN-008",
        "name": "Tech Park Detention Basin",
        "zone": "Eastern Basin",
        "latitude": 12.9665,
        "longitude": 77.6382,
        "drain_depth_cm": 200.0,
        "warning_threshold_cm": 120.0,
        "critical_threshold_cm": 155.0,
        "rainfall_threshold_mm": 50.0,
        "blockage_status": "Clear",
        "blockage_score": 9.0,
        "sensor_status": "Online",
        "current_water_level_cm": 44.0,
        "current_rainfall_mm": 16.0,
        "description": "Modern high-capacity stormwater retention vault with automated trash rack.",
        "trend": "steady",
    },
    {
        "code": "DRN-009",
        "name": "North Ring Road Box Culvert",
        "zone": "Greenway North",
        "latitude": 12.9945,
        "longitude": 77.6061,
        "drain_depth_cm": 155.0,
        "warning_threshold_cm": 88.0,
        "critical_threshold_cm": 120.0,
        "rainfall_threshold_mm": 38.0,
        "blockage_status": "Clear",
        "blockage_score": 19.0,
        "sensor_status": "Online",
        "current_water_level_cm": 51.0,
        "current_rainfall_mm": 22.0,
        "description": "Arterial ring-road crossing drain collecting uphill surface runoff.",
        "trend": "steady",
    },
    {
        "code": "DRN-010",
        "name": "Harbor Lowland Trunk Drain",
        "zone": "Lakefront Lowland",
        "latitude": 12.9585,
        "longitude": 77.6115,
        "drain_depth_cm": 145.0,
        "warning_threshold_cm": 82.0,
        "critical_threshold_cm": 112.0,
        "rainfall_threshold_mm": 32.0,
        "blockage_status": "Partial Blockage",
        "blockage_score": 57.0,
        "sensor_status": "Online",
        "current_water_level_cm": 97.5,
        "current_rainfall_mm": 56.5,
        "description": "Low-gradient basin outfall sensitive to intense rainfall backpressure.",
        "trend": "rising",
    },
    {
        "code": "DRN-011",
        "name": "Westside Heritage Sub-Drain",
        "zone": "Transit District",
        "latitude": 12.9688,
        "longitude": 77.5642,
        "drain_depth_cm": 125.0,
        "warning_threshold_cm": 70.0,
        "critical_threshold_cm": 95.0,
        "rainfall_threshold_mm": 30.0,
        "blockage_status": "Clear",
        "blockage_score": 16.0,
        "sensor_status": "Anomaly",
        "current_water_level_cm": 58.0,
        "current_rainfall_mm": 19.5,
        "description": "Older brick-lined sub-drain showing intermittent sensor echo spikes.",
        "trend": "anomaly",
    },
    {
        "code": "DRN-012",
        "name": "University Campus Retention Drain",
        "zone": "Greenway North",
        "latitude": 12.9895,
        "longitude": 77.5748,
        "drain_depth_cm": 150.0,
        "warning_threshold_cm": 85.0,
        "critical_threshold_cm": 115.0,
        "rainfall_threshold_mm": 35.0,
        "blockage_status": "Clear",
        "blockage_score": 11.0,
        "sensor_status": "Online",
        "current_water_level_cm": 26.0,
        "current_rainfall_mm": 8.0,
        "description": "Campus stormwater channel connected to permeable bioswale overflow.",
        "trend": "steady",
    },
]


def seed_database(db: Session, base_dir: Path) -> None:
    sample_dir = base_dir / "sample_images"
    ensure_sample_drain_images(sample_dir)

    # Seed users
    if db.query(User).count() == 0:
        users = [
            User(
                username="demo",
                email="demo@drainvision.ai",
                full_name="Judge Demo Operator",
                role="Municipal Operations Lead",
                password_hash=hash_password("drainvision2026"),
                is_demo=True,
            ),
            User(
                username="admin",
                email="admin@drainvision.ai",
                full_name="Dr. Maya Lin (City Hydrology)",
                role="System Administrator",
                password_hash=hash_password("admin123"),
                is_demo=False,
            ),
        ]
        db.add_all(users)
        db.commit()

    # Seed locations & historical readings
    if db.query(Location).count() == 0:
        rng = random.Random(42)
        now = datetime.now(timezone.utc)
        created_locs = []

        for item in SEED_LOCATIONS:
            trend = item["trend"]
            loc_data = {k: v for k, v in item.items() if k != "trend"}
            loc = Location(**loc_data, last_updated=now, created_at=now - timedelta(days=14))
            db.add(loc)
            db.flush()
            created_locs.append((loc, trend))

        for loc, trend in created_locs:
            steps = 16
            target_level = loc.current_water_level_cm
            target_rain = loc.current_rainfall_mm
            prev_val = None

            for idx in range(steps):
                ts = now - timedelta(minutes=30 * (steps - 1 - idx))
                progress = idx / max(steps - 1, 1)

                if trend == "surge":
                    level = max(28.0, target_level * (0.42 + 0.58 * progress) + rng.uniform(-3.0, 3.5))
                    rain = max(8.0, target_rain * (0.35 + 0.65 * progress) + rng.uniform(-3.0, 4.0))
                elif trend == "rising":
                    level = max(24.0, target_level * (0.58 + 0.42 * progress) + rng.uniform(-2.5, 2.5))
                    rain = max(5.0, target_rain * (0.50 + 0.50 * progress) + rng.uniform(-2.0, 3.0))
                elif trend == "anomaly":
                    level = target_level * 0.72 + rng.uniform(-4.0, 4.0)
                    if idx in (steps - 4, steps - 1):
                        level = target_level + (18.0 if idx == steps - 4 else 0.0)
                    rain = max(4.0, target_rain + rng.uniform(-5.0, 5.0))
                else:
                    level = max(12.0, target_level + rng.uniform(-4.5, 4.5))
                    rain = max(0.0, target_rain + rng.uniform(-3.5, 3.5))

                if idx == steps - 1:
                    level = target_level
                    rain = target_rain

                level = round(level, 1)
                rain = round(rain, 1)
                delta = round(level - prev_val, 2) if prev_val is not None else 0.0
                prev_val = level

                is_anom = (trend == "anomaly" and idx in (steps - 4, steps - 1)) or abs(delta) >= 14.0
                anom_score = round(rng.uniform(0.72, 0.91), 3) if is_anom else round(rng.uniform(0.08, 0.34), 3)
                open_ratio = max(0.15, 1.0 - (loc.blockage_score / 115.0))
                flow = round(max(2.0, (level * 0.48 + rain * 0.65) * open_ratio), 1)

                db.add(
                    SensorReading(
                        location_id=loc.id,
                        timestamp=ts,
                        water_level_cm=level,
                        rainfall_mm_hr=rain,
                        flow_rate_lps=flow,
                        water_level_delta_cm=delta,
                        is_anomaly=is_anom,
                        anomaly_score=anom_score,
                        sensor_status="Anomaly" if is_anom else "Online",
                        notes="Seeded historical telemetry" if not is_anom else "Seeded ultrasonic spike anomaly",
                    )
                )

        db.commit()

        # Seed realistic alerts
        loc_by_code = {loc.code: loc for loc, _ in created_locs}
        sample_alerts = [
            Alert(
                location_id=loc_by_code["DRN-001"].id,
                severity="Critical",
                category="Threshold Exceeded",
                reason="Water level reached 121.5 cm, exceeding critical threshold (115.0 cm) amid severe debris buildup.",
                water_level_cm=121.5,
                risk_score=89.4,
                status="Active",
                created_at=now - timedelta(minutes=18),
            ),
            Alert(
                location_id=loc_by_code["DRN-006"].id,
                severity="High",
                category="High Flood Risk",
                reason="Composite flood risk score reached 84.2/100 due to 61.0 mm/hr rainfall and 81/100 silt blockage.",
                water_level_cm=116.0,
                risk_score=84.2,
                status="Active",
                created_at=now - timedelta(minutes=34),
            ),
            Alert(
                location_id=loc_by_code["DRN-004"].id,
                severity="High",
                category="Sensor Anomaly",
                reason="IsolationForest flagged abrupt ultrasonic reading oscillation (+18.0 cm jump) at East Canal Gate B.",
                water_level_cm=108.0,
                risk_score=73.6,
                status="Active",
                created_at=now - timedelta(minutes=47),
            ),
            Alert(
                location_id=loc_by_code["DRN-010"].id,
                severity="Medium",
                category="Threshold Exceeded",
                reason="Water level reached 97.5 cm above warning threshold (82.0 cm) during 56.5 mm/hr rainfall.",
                water_level_cm=97.5,
                risk_score=68.5,
                status="Active",
                created_at=now - timedelta(hours=1, minutes=12),
            ),
            Alert(
                location_id=loc_by_code["DRN-003"].id,
                severity="Medium",
                category="Threshold Exceeded",
                reason="Rising water level (91.0 cm) detected at Railway Junction Siphon Inlet.",
                water_level_cm=91.0,
                risk_score=62.1,
                status="Acknowledged",
                acknowledged_by="demo",
                acknowledged_at=now - timedelta(minutes=40),
                created_at=now - timedelta(hours=2, minutes=15),
            ),
            Alert(
                location_id=loc_by_code["DRN-011"].id,
                severity="Medium",
                category="Sensor Anomaly",
                reason="Intermittent echo variance flagged by IsolationForest; scheduled sensor probe inspection.",
                water_level_cm=58.0,
                risk_score=44.8,
                status="Resolved",
                acknowledged_by="admin",
                acknowledged_at=now - timedelta(hours=5),
                created_at=now - timedelta(hours=8),
            ),
        ]
        db.add_all(sample_alerts)
        db.commit()

    # Seed sample image analysis logs if empty
    if db.query(ImageAnalysis).count() == 0:
        first_loc = db.query(Location).filter(Location.code == "DRN-001").first()
        for fname in ["sample_clear_drain.png", "sample_severe_clog.png"]:
            fpath = sample_dir / fname
            if fpath.exists():
                result = analyze_drainage_image(fpath, is_sample=True)
                db.add(
                    ImageAnalysis(
                        location_id=first_loc.id if first_loc and "severe" in fname else None,
                        filename=fname,
                        image_url=f"/api/vision/sample-file/{fname}",
                        is_sample=True,
                        visual_condition=result["visual_condition"],
                        blockage_indicators_json=json.dumps(result["blockage_indicators"]),
                        blockage_severity_score=result["blockage_severity_score"],
                        cv_metrics_json=json.dumps(result["cv_metrics"]),
                        confidence_supported=result["confidence_supported"],
                        confidence_note=result["confidence_note"],
                        summary=result["summary"],
                        recommended_action=result["recommended_action"],
                    )
                )
        db.commit()
