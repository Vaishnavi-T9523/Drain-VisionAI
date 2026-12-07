from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..ml.risk_model import risk_engine
from ..models import Location
from ..schemas import RiskAssessmentOut, RiskFactorOut, RiskSimulationRequest
from ..services.simulator import compute_location_risk

router = APIRouter(prefix="/api/risk", tags=["AI Flood Risk Prediction"])


@router.get("/locations", response_model=List[RiskAssessmentOut])
def assess_all_locations(db: Session = Depends(get_db)):
    locations = db.query(Location).order_by(Location.code.asc()).all()
    results: List[RiskAssessmentOut] = []
    for loc in locations:
        res = compute_location_risk(db, loc)
        results.append(
            RiskAssessmentOut(
                location_id=loc.id,
                location_name=f"{loc.code} - {loc.name}",
                risk_score=res.risk_score,
                risk_level=res.risk_level,
                inspection_priority=res.inspection_priority,
                recommended_action=res.recommended_action,
                anomaly_detected=res.anomaly_detected,
                anomaly_score=res.anomaly_score,
                contributing_factors=[RiskFactorOut(**f) for f in res.contributing_factors],
                model_info=res.model_info,
                simulation_disclaimer=res.simulation_disclaimer,
            )
        )
    results.sort(key=lambda r: r.risk_score, reverse=True)
    return results


@router.get("/location/{location_id}", response_model=RiskAssessmentOut)
def assess_single_location(location_id: int, db: Session = Depends(get_db)):
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found.")
    res = compute_location_risk(db, loc)
    return RiskAssessmentOut(
        location_id=loc.id,
        location_name=f"{loc.code} - {loc.name}",
        risk_score=res.risk_score,
        risk_level=res.risk_level,
        inspection_priority=res.inspection_priority,
        recommended_action=res.recommended_action,
        anomaly_detected=res.anomaly_detected,
        anomaly_score=res.anomaly_score,
        contributing_factors=[RiskFactorOut(**f) for f in res.contributing_factors],
        model_info=res.model_info,
        simulation_disclaimer=res.simulation_disclaimer,
    )


@router.post("/predict", response_model=RiskAssessmentOut)
def predict_what_if(payload: RiskSimulationRequest):
    res = risk_engine.evaluate(
        water_level_cm=payload.water_level_cm,
        drain_depth_cm=payload.drain_depth_cm,
        rainfall_mm_hr=payload.rainfall_mm_hr,
        recent_delta_cm=payload.recent_delta_cm,
        blockage_score=payload.blockage_score,
        historical_avg_level_cm=payload.historical_avg_level_cm,
    )
    return RiskAssessmentOut(
        location_id=None,
        location_name="Interactive What-If Scenario",
        risk_score=res.risk_score,
        risk_level=res.risk_level,
        inspection_priority=res.inspection_priority,
        recommended_action=res.recommended_action,
        anomaly_detected=res.anomaly_detected,
        anomaly_score=res.anomaly_score,
        contributing_factors=[RiskFactorOut(**f) for f in res.contributing_factors],
        model_info=res.model_info,
        simulation_disclaimer=res.simulation_disclaimer,
    )
