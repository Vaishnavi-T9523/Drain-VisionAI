from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    role: str
    is_demo: bool

    model_config = {"from_attributes": True}


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class LocationBase(BaseModel):
    code: str = Field(..., min_length=2, max_length=32)
    name: str = Field(..., min_length=2, max_length=140)
    zone: str = Field(..., min_length=2, max_length=80)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    drain_depth_cm: float = Field(default=150.0, gt=20.0, le=500.0)
    warning_threshold_cm: float = Field(default=85.0, gt=10.0, le=450.0)
    critical_threshold_cm: float = Field(default=115.0, gt=15.0, le=490.0)
    rainfall_threshold_mm: float = Field(default=35.0, gt=1.0, le=300.0)
    blockage_status: str = Field(default="Clear")
    blockage_score: float = Field(default=10.0, ge=0.0, le=100.0)
    sensor_status: str = Field(default="Online")
    current_water_level_cm: float = Field(default=30.0, ge=0.0, le=500.0)
    current_rainfall_mm: float = Field(default=5.0, ge=0.0, le=300.0)
    description: str = ""


class LocationCreate(LocationBase):
    pass


class LocationUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=140)
    zone: Optional[str] = Field(default=None, min_length=2, max_length=80)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    drain_depth_cm: Optional[float] = Field(default=None, gt=20.0, le=500.0)
    warning_threshold_cm: Optional[float] = Field(default=None, gt=10.0, le=450.0)
    critical_threshold_cm: Optional[float] = Field(default=None, gt=15.0, le=490.0)
    rainfall_threshold_mm: Optional[float] = Field(default=None, gt=1.0, le=300.0)
    blockage_status: Optional[str] = None
    blockage_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    sensor_status: Optional[str] = None
    current_water_level_cm: Optional[float] = Field(default=None, ge=0.0, le=500.0)
    current_rainfall_mm: Optional[float] = Field(default=None, ge=0.0, le=300.0)
    description: Optional[str] = None


class RiskFactorOut(BaseModel):
    factor: str
    impact_points: float
    detail: str


class RiskAssessmentOut(BaseModel):
    location_id: Optional[int] = None
    location_name: Optional[str] = None
    risk_score: float
    risk_level: str  # Low, Medium, High
    inspection_priority: str
    recommended_action: str
    anomaly_detected: bool
    anomaly_score: float
    contributing_factors: List[RiskFactorOut]
    model_info: str
    simulation_disclaimer: str


class LocationOut(LocationBase):
    id: int
    last_updated: datetime
    created_at: datetime
    risk_score: float = 0.0
    risk_level: str = "Low"
    recommended_action: str = ""
    anomaly_detected: bool = False
    active_alerts_count: int = 0

    model_config = {"from_attributes": True}


class SensorReadingOut(BaseModel):
    id: int
    location_id: int
    location_code: Optional[str] = None
    location_name: Optional[str] = None
    timestamp: datetime
    water_level_cm: float
    rainfall_mm_hr: float
    flow_rate_lps: float
    water_level_delta_cm: float
    is_anomaly: bool
    anomaly_score: float
    sensor_status: str
    notes: str

    model_config = {"from_attributes": True}


class SimulationRequest(BaseModel):
    scenario: str = Field(
        default="normal",
        description="normal | rain_surge | blockage_buildup | sensor_anomaly | drain_relief",
    )
    intensity: float = Field(default=1.0, ge=0.2, le=3.0)
    location_id: Optional[int] = None


class RiskSimulationRequest(BaseModel):
    water_level_cm: float = Field(..., ge=0.0, le=300.0)
    drain_depth_cm: float = Field(default=150.0, gt=20.0, le=500.0)
    rainfall_mm_hr: float = Field(..., ge=0.0, le=250.0)
    recent_delta_cm: float = Field(default=0.0, ge=-50.0, le=100.0)
    blockage_score: float = Field(default=15.0, ge=0.0, le=100.0)
    historical_avg_level_cm: float = Field(default=42.0, ge=0.0, le=300.0)


class AlertOut(BaseModel):
    id: int
    location_id: int
    location_code: str
    location_name: str
    severity: str
    category: str
    reason: str
    water_level_cm: float
    risk_score: float
    status: str
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    created_at: datetime


class AlertActionRequest(BaseModel):
    status: str = Field(default="Acknowledged")


class ImageAnalysisOut(BaseModel):
    id: int
    location_id: Optional[int] = None
    filename: str
    image_url: str
    is_sample: bool
    visual_condition: str
    blockage_indicators: List[str]
    blockage_severity_score: float
    cv_metrics: Dict[str, Any]
    confidence_supported: bool
    confidence_note: str
    summary: str
    recommended_action: str
    created_at: datetime
