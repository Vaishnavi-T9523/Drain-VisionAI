from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, SessionLocal, engine
from .routers import alerts, auth, dashboard, locations, reports, risk, sensors, vision
from .seed import seed_database

BASE_DIR = Path(__file__).resolve().parent.parent


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db, BASE_DIR)
    finally:
        db.close()
    yield


app = FastAPI(
    title="DrainVision AI API",
    description=(
        "Intelligent Urban Drainage Monitoring and Flood Risk Detection System. "
        "Software-only prototype powered by FastAPI, SQLite, Scikit-learn, and OpenCV."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(locations.router)
app.include_router(sensors.router)
app.include_router(risk.router)
app.include_router(vision.router)
app.include_router(alerts.router)
app.include_router(reports.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": "DrainVision AI",
        "mode": "Software Prototype (Simulated Telemetry)",
    }
