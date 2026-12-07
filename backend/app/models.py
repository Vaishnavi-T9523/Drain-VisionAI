from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False)
    full_name = Column(String(120), nullable=False)
    role = Column(String(40), default="Municipal Operator")
    password_hash = Column(String(256), nullable=False)
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Location(Base):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(140), nullable=False)
    zone = Column(String(80), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    drain_depth_cm = Column(Float, default=150.0)
    warning_threshold_cm = Column(Float, default=85.0)
    critical_threshold_cm = Column(Float, default=115.0)
    rainfall_threshold_mm = Column(Float, default=35.0)
    blockage_status = Column(String(40), default="Clear")
    blockage_score = Column(Float, default=10.0)
    sensor_status = Column(String(40), default="Online")
    current_water_level_cm = Column(Float, default=30.0)
    current_rainfall_mm = Column(Float, default=5.0)
    description = Column(Text, default="")
    last_updated = Column(DateTime(timezone=True), default=utcnow)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    readings = relationship(
        "SensorReading",
        back_populates="location",
        cascade="all, delete-orphan",
        order_by="SensorReading.timestamp.desc()",
    )
    alerts = relationship(
        "Alert",
        back_populates="location",
        cascade="all, delete-orphan",
        order_by="Alert.created_at.desc()",
    )


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("locations.id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow, index=True)
    water_level_cm = Column(Float, nullable=False)
    rainfall_mm_hr = Column(Float, nullable=False)
    flow_rate_lps = Column(Float, nullable=False)
    water_level_delta_cm = Column(Float, default=0.0)
    is_anomaly = Column(Boolean, default=False)
    anomaly_score = Column(Float, default=0.0)
    sensor_status = Column(String(40), default="Online")
    notes = Column(String(240), default="")

    location = relationship("Location", back_populates="readings")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("locations.id", ondelete="CASCADE"), nullable=False, index=True)
    severity = Column(String(24), nullable=False, index=True)  # Low, Medium, High, Critical
    category = Column(String(60), nullable=False)
    reason = Column(Text, nullable=False)
    water_level_cm = Column(Float, default=0.0)
    risk_score = Column(Float, default=0.0)
    status = Column(String(24), default="Active", index=True)  # Active, Acknowledged, Resolved
    acknowledged_by = Column(String(80), nullable=True)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, index=True)

    location = relationship("Location", back_populates="alerts")


class ImageAnalysis(Base):
    __tablename__ = "image_analyses"

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("locations.id", ondelete="SET NULL"), nullable=True)
    filename = Column(String(200), nullable=False)
    image_url = Column(String(300), nullable=False)
    is_sample = Column(Boolean, default=False)
    visual_condition = Column(String(80), nullable=False)
    blockage_indicators_json = Column(Text, nullable=False)
    blockage_severity_score = Column(Float, nullable=False)
    cv_metrics_json = Column(Text, nullable=False)
    confidence_supported = Column(Boolean, default=False)
    confidence_note = Column(Text, nullable=False)
    summary = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
