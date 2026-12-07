from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Alert, Location, SensorReading
from ..schemas import LocationCreate, LocationOut, LocationUpdate, SensorReadingOut
from ..services.simulator import compute_location_risk

router = APIRouter(prefix="/api/locations", tags=["Locations"])


def _serialize_location(db: Session, loc: Location) -> LocationOut:
    risk = compute_location_risk(db, loc)
    active_alerts = (
        db.query(Alert)
        .filter(Alert.location_id == loc.id, Alert.status == "Active")
        .count()
    )
    return LocationOut(
        id=loc.id,
        code=loc.code,
        name=loc.name,
        zone=loc.zone,
        latitude=loc.latitude,
        longitude=loc.longitude,
        drain_depth_cm=loc.drain_depth_cm,
        warning_threshold_cm=loc.warning_threshold_cm,
        critical_threshold_cm=loc.critical_threshold_cm,
        rainfall_threshold_mm=loc.rainfall_threshold_mm,
        blockage_status=loc.blockage_status,
        blockage_score=loc.blockage_score,
        sensor_status=loc.sensor_status,
        current_water_level_cm=loc.current_water_level_cm,
        current_rainfall_mm=loc.current_rainfall_mm,
        description=loc.description,
        last_updated=loc.last_updated,
        created_at=loc.created_at,
        risk_score=risk.risk_score,
        risk_level=risk.risk_level,
        recommended_action=risk.recommended_action,
        anomaly_detected=risk.anomaly_detected,
        active_alerts_count=active_alerts,
    )


@router.get("", response_model=List[LocationOut])
def list_locations(db: Session = Depends(get_db)):
    locations = db.query(Location).order_by(Location.code.asc()).all()
    return [_serialize_location(db, loc) for loc in locations]


@router.post("", response_model=LocationOut, status_code=status.HTTP_201_CREATED)
def create_location(payload: LocationCreate, db: Session = Depends(get_db)):
    existing = db.query(Location).filter(Location.code == payload.code.strip()).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Location code '{payload.code}' already exists.",
        )
    if payload.warning_threshold_cm >= payload.critical_threshold_cm:
        raise HTTPException(
            status_code=400,
            detail="Warning threshold must be lower than critical threshold.",
        )

    now = datetime.now(timezone.utc)
    loc = Location(
        **payload.model_dump(),
        last_updated=now,
        created_at=now,
    )
    db.add(loc)
    db.flush()

    open_ratio = max(0.15, 1.0 - (loc.blockage_score / 115.0))
    flow = round(max(2.0, (loc.current_water_level_cm * 0.48 + loc.current_rainfall_mm * 0.65) * open_ratio), 1)
    db.add(
        SensorReading(
            location_id=loc.id,
            timestamp=now,
            water_level_cm=loc.current_water_level_cm,
            rainfall_mm_hr=loc.current_rainfall_mm,
            flow_rate_lps=flow,
            water_level_delta_cm=0.0,
            is_anomaly=loc.sensor_status == "Anomaly",
            anomaly_score=0.75 if loc.sensor_status == "Anomaly" else 0.15,
            sensor_status=loc.sensor_status,
            notes="Initial reading on location registration",
        )
    )
    db.commit()
    db.refresh(loc)
    return _serialize_location(db, loc)


@router.get("/{location_id}", response_model=LocationOut)
def get_location(location_id: int, db: Session = Depends(get_db)):
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found.")
    return _serialize_location(db, loc)


@router.put("/{location_id}", response_model=LocationOut)
def update_location(location_id: int, payload: LocationUpdate, db: Session = Depends(get_db)):
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found.")

    updates = payload.model_dump(exclude_unset=True)
    new_warn = updates.get("warning_threshold_cm", loc.warning_threshold_cm)
    new_crit = updates.get("critical_threshold_cm", loc.critical_threshold_cm)
    if new_warn >= new_crit:
        raise HTTPException(
            status_code=400,
            detail="Warning threshold must be lower than critical threshold.",
        )

    for k, v in updates.items():
        setattr(loc, k, v)
    loc.last_updated = datetime.now(timezone.utc)
    db.commit()
    db.refresh(loc)
    return _serialize_location(db, loc)


@router.delete("/{location_id}", status_code=status.HTTP_200_OK)
def delete_location(location_id: int, db: Session = Depends(get_db)):
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found.")
    db.delete(loc)
    db.commit()
    return {"deleted": True, "id": location_id}


@router.get("/{location_id}/history", response_model=List[SensorReadingOut])
def get_location_history(location_id: int, limit: int = 30, db: Session = Depends(get_db)):
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found.")
    readings = (
        db.query(SensorReading)
        .filter(SensorReading.location_id == location_id)
        .order_by(SensorReading.timestamp.desc())
        .limit(min(max(limit, 1), 200))
        .all()
    )
    return [
        SensorReadingOut(
            id=r.id,
            location_id=r.location_id,
            location_code=loc.code,
            location_name=loc.name,
            timestamp=r.timestamp,
            water_level_cm=r.water_level_cm,
            rainfall_mm_hr=r.rainfall_mm_hr,
            flow_rate_lps=r.flow_rate_lps,
            water_level_delta_cm=r.water_level_delta_cm,
            is_anomaly=r.is_anomaly,
            anomaly_score=r.anomaly_score,
            sensor_status=r.sensor_status,
            notes=r.notes,
        )
        for r in reversed(readings)
    ]
