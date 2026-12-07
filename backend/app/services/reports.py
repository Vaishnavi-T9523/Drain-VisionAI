import csv
import io
from datetime import datetime, timezone
from typing import Any, Dict, List
from fpdf import FPDF
from sqlalchemy.orm import Session

from ..models import Alert, Location, SensorReading
from .simulator import compute_location_risk


def build_report_data(db: Session) -> Dict[str, Any]:
    locations = db.query(Location).order_by(Location.code.asc()).all()
    alerts = db.query(Alert).order_by(Alert.created_at.desc()).limit(40).all()
    anomalies = (
        db.query(SensorReading)
        .filter(SensorReading.is_anomaly.is_(True))
        .order_by(SensorReading.timestamp.desc())
        .limit(25)
        .all()
    )

    loc_map = {loc.id: loc for loc in locations}
    location_rows: List[Dict[str, Any]] = []
    risk_counts = {"Low": 0, "Medium": 0, "High": 0}

    for loc in locations:
        risk = compute_location_risk(db, loc)
        risk_counts[risk.risk_level] = risk_counts.get(risk.risk_level, 0) + 1
        location_rows.append(
            {
                "id": loc.id,
                "code": loc.code,
                "name": loc.name,
                "zone": loc.zone,
                "water_level_cm": loc.current_water_level_cm,
                "warning_threshold_cm": loc.warning_threshold_cm,
                "critical_threshold_cm": loc.critical_threshold_cm,
                "rainfall_mm": loc.current_rainfall_mm,
                "blockage_status": loc.blockage_status,
                "blockage_score": loc.blockage_score,
                "sensor_status": loc.sensor_status,
                "risk_score": risk.risk_score,
                "risk_level": risk.risk_level,
                "inspection_priority": risk.inspection_priority,
                "recommended_action": risk.recommended_action,
                "anomaly_detected": risk.anomaly_detected,
                "last_updated": loc.last_updated.isoformat() if loc.last_updated else "",
            }
        )

    location_rows.sort(key=lambda r: r["risk_score"], reverse=True)

    avg_water = round(
        sum(r["water_level_cm"] for r in location_rows) / max(len(location_rows), 1), 1
    )
    avg_rain = round(
        sum(r["rainfall_mm"] for r in location_rows) / max(len(location_rows), 1), 1
    )

    alert_rows = [
        {
            "id": a.id,
            "location_code": loc_map[a.location_id].code if a.location_id in loc_map else f"LOC-{a.location_id}",
            "location_name": loc_map[a.location_id].name if a.location_id in loc_map else "Unknown",
            "severity": a.severity,
            "category": a.category,
            "status": a.status,
            "reason": a.reason,
            "water_level_cm": a.water_level_cm,
            "risk_score": a.risk_score,
            "created_at": a.created_at.isoformat() if a.created_at else "",
        }
        for a in alerts
    ]

    anomaly_rows = [
        {
            "id": r.id,
            "location_code": loc_map[r.location_id].code if r.location_id in loc_map else f"LOC-{r.location_id}",
            "location_name": loc_map[r.location_id].name if r.location_id in loc_map else "Unknown",
            "water_level_cm": r.water_level_cm,
            "delta_cm": r.water_level_delta_cm,
            "rainfall_mm_hr": r.rainfall_mm_hr,
            "anomaly_score": r.anomaly_score,
            "notes": r.notes,
            "timestamp": r.timestamp.isoformat() if r.timestamp else "",
        }
        for r in anomalies
    ]

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "total_locations": len(location_rows),
            "normal_locations": risk_counts["Low"],
            "attention_locations": risk_counts["Medium"],
            "high_risk_locations": risk_counts["High"],
            "average_water_level_cm": avg_water,
            "average_rainfall_mm": avg_rain,
            "active_alerts": sum(1 for a in alert_rows if a["status"] == "Active"),
            "anomalies_recorded": len(anomaly_rows),
        },
        "risk_distribution": risk_counts,
        "locations_prioritized": location_rows,
        "alerts": alert_rows,
        "anomalies": anomaly_rows,
    }


def generate_csv_report(report: Dict[str, Any]) -> bytes:
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["DrainVision AI - Urban Drainage & Flood Risk Report"])
    writer.writerow(["Generated At (UTC)", report["generated_at"]])
    writer.writerow([])

    s = report["summary"]
    writer.writerow(["SUMMARY METRICS"])
    writer.writerow(["Total Monitored Locations", s["total_locations"]])
    writer.writerow(["Normal (Low Risk)", s["normal_locations"]])
    writer.writerow(["Moderate (Medium Risk)", s["attention_locations"]])
    writer.writerow(["High Risk", s["high_risk_locations"]])
    writer.writerow(["Average Water Level (cm)", s["average_water_level_cm"]])
    writer.writerow(["Average Rainfall (mm/hr)", s["average_rainfall_mm"]])
    writer.writerow(["Active Alerts", s["active_alerts"]])
    writer.writerow([])

    writer.writerow(["INSPECTION PRIORITIES & SENSOR TELEMETRY"])
    writer.writerow([
        "Code", "Location Name", "Zone", "Risk Score", "Risk Level",
        "Inspection Priority", "Water Level (cm)", "Rainfall (mm/hr)",
        "Blockage Status", "Blockage Score", "Sensor Status", "Anomaly Flag", "Recommended Action"
    ])
    for row in report["locations_prioritized"]:
        writer.writerow([
            row["code"],
            row["name"],
            row["zone"],
            row["risk_score"],
            row["risk_level"],
            row["inspection_priority"],
            row["water_level_cm"],
            row["rainfall_mm"],
            row["blockage_status"],
            row["blockage_score"],
            row["sensor_status"],
            "YES" if row["anomaly_detected"] else "NO",
            row["recommended_action"],
        ])

    writer.writerow([])
    writer.writerow(["RECENT ALERT HISTORY"])
    writer.writerow(["ID", "Code", "Location", "Severity", "Category", "Status", "Water Level (cm)", "Risk Score", "Reason", "Created At"])
    for a in report["alerts"]:
        writer.writerow([
            a["id"], a["location_code"], a["location_name"], a["severity"],
            a["category"], a["status"], a["water_level_cm"], a["risk_score"],
            a["reason"], a["created_at"],
        ])

    writer.writerow([])
    writer.writerow(["DETECTED ML ANOMALIES"])
    writer.writerow(["ID", "Code", "Location", "Water Level (cm)", "Delta (cm)", "Rainfall (mm/hr)", "Anomaly Score", "Timestamp", "Notes"])
    for an in report["anomalies"]:
        writer.writerow([
            an["id"], an["location_code"], an["location_name"], an["water_level_cm"],
            an["delta_cm"], an["rainfall_mm_hr"], an["anomaly_score"], an["timestamp"], an["notes"],
        ])

    return output.getvalue().encode("utf-8")


def _safe_ascii(text: str) -> str:
    return str(text).encode("latin-1", "replace").decode("latin-1")


def generate_pdf_report(report: Dict[str, Any]) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header banner
    pdf.set_fill_color(10, 25, 47)
    pdf.rect(0, 0, 210, 32, "F")
    pdf.set_text_color(34, 211, 238)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_xy(12, 8)
    pdf.cell(0, 8, "DrainVision AI - Drainage & Flood Risk Report", ln=True)
    pdf.set_text_color(203, 213, 225)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_x(12)
    pdf.cell(0, 6, f"Generated UTC: {report['generated_at'][:19].replace('T', ' ')}  |  Simulated Prototype Telemetry", ln=True)

    pdf.set_y(38)
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "1. Executive Drainage Health Summary", ln=True)

    s = report["summary"]
    pdf.set_font("Helvetica", "", 10)
    summary_lines = [
        f"Total Monitored Locations: {s['total_locations']}   |   Normal (Low Risk): {s['normal_locations']}   |   Attention (Medium): {s['attention_locations']}   |   High Risk: {s['high_risk_locations']}",
        f"Average Water Level: {s['average_water_level_cm']} cm   |   Average Rainfall Intensity: {s['average_rainfall_mm']} mm/hr",
        f"Active Unresolved Alerts: {s['active_alerts']}   |   ML Anomalies Logged: {s['anomalies_recorded']}",
    ]
    for line in summary_lines:
        pdf.cell(0, 6, _safe_ascii(line), ln=True)

    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "2. Prioritized Inspection Queue & Location Status", ln=True)

    # Table header
    pdf.set_fill_color(15, 41, 66)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8)
    col_widths = [18, 52, 22, 20, 22, 24, 32]
    headers = ["Code", "Location", "Water (cm)", "Rain", "Risk", "Level", "Sensor / Blockage"]
    for w, h in zip(col_widths, headers):
        pdf.cell(w, 7, h, border=1, fill=True)
    pdf.ln()

    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "", 8)
    for row in report["locations_prioritized"]:
        pdf.cell(col_widths[0], 6, _safe_ascii(row["code"]), border=1)
        pdf.cell(col_widths[1], 6, _safe_ascii(row["name"][:30]), border=1)
        pdf.cell(col_widths[2], 6, f"{row['water_level_cm']:.1f}", border=1)
        pdf.cell(col_widths[3], 6, f"{row['rainfall_mm']:.1f} mm", border=1)
        pdf.cell(col_widths[4], 6, f"{row['risk_score']:.1f}/100", border=1)
        pdf.cell(col_widths[5], 6, _safe_ascii(row["risk_level"]), border=1)
        pdf.cell(col_widths[6], 6, _safe_ascii(f"{row['sensor_status']} / {row['blockage_status'][:11]}"), border=1)
        pdf.ln()

    pdf.ln(4)
    pdf.set_x(10)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "3. Top Recommended Inspection Actions", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    for row in report["locations_prioritized"][:5]:
        pdf.set_x(10)
        pdf.multi_cell(
            190,
            5,
            _safe_ascii(
                f"[{row['code']} - {row['name']}] ({row['risk_level']} {row['risk_score']}/100) "
                f"{row['inspection_priority']}: {row['recommended_action']}"
            ),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.ln(1)

    pdf.ln(3)
    pdf.set_x(10)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "4. Recent Alerts & Detected Anomalies", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 8.5)
    for a in report["alerts"][:10]:
        pdf.set_x(10)
        pdf.multi_cell(
            190,
            5,
            _safe_ascii(
                f"- [{a['severity']}] {a['location_code']} ({a['status']}): {a['reason']}"
            ),
            new_x="LMARGIN",
            new_y="NEXT",
        )

    pdf.ln(3)
    pdf.set_x(10)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(100, 116, 139)
    pdf.multi_cell(
        190,
        4.5,
        "Disclaimer: DrainVision AI uses simulated IoT telemetry and prototype Scikit-learn / OpenCV "
        "models for municipal demonstration purposes. Values do not represent validated hydrological forecasts.",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    raw = pdf.output(dest="S")
    if isinstance(raw, (bytes, bytearray)):
        return bytes(raw)
    return raw.encode("latin-1")
