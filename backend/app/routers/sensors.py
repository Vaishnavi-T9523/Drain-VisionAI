from typing import List, Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Location, SensorReading
from ..schemas import SensorReadingOut, SimulationRequest
from ..services.simulator import run_simulation_step

router = APIRouter(prefix="/api/sensors", tags=["Sensor Monitoring & Simulation"])


@router.get("/readings", response_model=List[SensorReadingOut])
def list_sensor_readings(
    location_id: Optional[int] = None,
    limit: int = 60,
    db: Session = Depends(get_db),
):
    locations = {loc.id: loc for loc in db.query(Location).all()}
    query = db.query(SensorReading)
    if location_id is not None:
        query = query.filter(SensorReading.location_id == location_id)

    readings = query.order_by(SensorReading.timestamp.desc()).limit(min(max(limit, 1), 250)).all()
    return [
        SensorReadingOut(
            id=r.id,
            location_id=r.location_id,
            location_code=locations[r.location_id].code if r.location_id in locations else "",
            location_name=locations[r.location_id].name if r.location_id in locations else "",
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
        for r in readings
    ]


@router.post("/simulate")
def simulate_sensors(payload: SimulationRequest, db: Session = Depends(get_db)):
    valid_scenarios = {"normal", "rain_surge", "blockage_buildup", "sensor_anomaly", "drain_relief"}
    scenario = payload.scenario if payload.scenario in valid_scenarios else "normal"
    return run_simulation_step(
        db=db,
        scenario=scenario,
        intensity=payload.intensity,
        location_id=payload.location_id,
    )
