from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user_optional
from ..database import get_db
from ..models import Alert, Location, User
from ..schemas import AlertActionRequest, AlertOut

router = APIRouter(prefix="/api/alerts", tags=["Alert Management"])


def _serialize_alert(a: Alert, loc_map: dict) -> AlertOut:
    loc = loc_map.get(a.location_id)
    return AlertOut(
        id=a.id,
        location_id=a.location_id,
        location_code=loc.code if loc else f"LOC-{a.location_id}",
        location_name=loc.name if loc else "Unknown Location",
        severity=a.severity,
        category=a.category,
        reason=a.reason,
        water_level_cm=a.water_level_cm,
        risk_score=a.risk_score,
        status=a.status,
        acknowledged_by=a.acknowledged_by,
        acknowledged_at=a.acknowledged_at,
        created_at=a.created_at,
    )


@router.get("", response_model=List[AlertOut])
def list_alerts(
    status: Optional[str] = None,
    severity: Optional[str] = None,
    db: Session = Depends(get_db),
):
    loc_map = {loc.id: loc for loc in db.query(Location).all()}
    query = db.query(Alert)
    if status and status != "All":
        query = query.filter(Alert.status == status)
    if severity and severity != "All":
        query = query.filter(Alert.severity == severity)
    alerts = query.order_by(Alert.created_at.desc()).limit(150).all()
    return [_serialize_alert(a, loc_map) for a in alerts]


@router.patch("/{alert_id}", response_model=AlertOut)
def update_alert_status(
    alert_id: int,
    payload: AlertActionRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")

    if payload.status not in {"Active", "Acknowledged", "Resolved"}:
        raise HTTPException(status_code=400, detail="Invalid alert status.")

    alert.status = payload.status
    if payload.status in {"Acknowledged", "Resolved"}:
        alert.acknowledged_by = current_user.username if current_user else "demo-operator"
        alert.acknowledged_at = datetime.now(timezone.utc)
    else:
        alert.acknowledged_by = None
        alert.acknowledged_at = None

    db.commit()
    db.refresh(alert)
    loc_map = {loc.id: loc for loc in db.query(Location).all()}
    return _serialize_alert(alert, loc_map)
