# DrainVision AI — Intelligent Urban Drainage Monitoring & Flood Risk Detection System

DrainVision AI is an open-source, software-only municipal drainage intelligence prototype that monitors simulated IoT storm-drain telemetry, screens drainage photographs with OpenCV, detects abnormal sensor patterns with Scikit-learn `IsolationForest`, computes explainable 0–100 flood risk scores, and prioritizes field inspections.

---

## Features & Modules

1. **Login & Judge Demo Mode**: Credential login (`demo` / `drainvision2026`, `admin` / `admin123`) plus one-click Judge Demo access.
2. **Admin Dashboard**: Live KPI cards, network water-level & rainfall trend area charts, overall drainage health donut chart, district risk comparison bar chart, recent alerts, and quick simulation controls.
3. **Interactive Drainage Map (Leaflet)**: Color-coded markers (Green = Normal, Yellow = Moderate, Red = High Risk) with interactive popups showing water depth, rainfall, risk score, last update, and recommended action.
4. **AI Drainage Image Analysis (OpenCV)**: Accepts `.jpg`, `.jpeg`, and `.png` uploads plus 4 bundled sample drainage photos. Displays uploaded image and analysis side by side. Runs genuine Canny edge, Laplacian texture, and HSV organic/plastic/ponding segmentation while honestly omitting calibrated confidence % since no domain-trained neural classifier is bundled.
5. **Smart Water-Level Monitoring**: Simulated ultrasonic depth sensors, rainfall intensity, flow rate, historical trends, scenario controls (`normal`, `rain_surge`, `blockage_buildup`, `sensor_anomaly`, `drain_relief`), and live auto-simulation mode.
6. **AI Flood Risk Prediction**: Transparent weighted 0–100 risk scorer + Scikit-learn `IsolationForest` anomaly detection with interactive What-If sliders and factor-by-factor explanations. Clearly distinguishes simulated prototype scoring from validated hydrological forecasts.
7. **Alert Management**: Automatic alerts on threshold breaches, sudden water surges, sensor anomalies, and high-risk states, with severity filtering and Acknowledge / Resolve workflows.
8. **Location Management**: Full CRUD (add, edit, delete) for drainage nodes, configurable warning/critical/rainfall thresholds, and per-location telemetry history.
9. **Reports & Analytics**: Live executive summary preview plus real downloadable **PDF** and **CSV** reports.
10. **About & API Docs**: Architecture documentation and direct link to FastAPI Swagger UI (`/docs`).

---

## Tech Stack

- **Frontend**: React 18, Vite, Tailwind CSS, Recharts, Leaflet (`react-leaflet`), Lucide Icons
- **Backend**: Python 3.12, FastAPI, SQLAlchemy, SQLite, PyJWT, FPDF2
- **AI / ML**: Scikit-learn (`IsolationForest`, `StandardScaler`), OpenCV (`opencv-python-headless`), NumPy, Pillow

---

## Demo Credentials

- **Demo Operator**: `demo` / `drainvision2026` (or click **One-Click Judge Demo Mode** on the login screen)
- **Administrator**: `admin` / `admin123`

---

## Setup & Execution

### 1. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

On first startup, the backend automatically:
- Creates the SQLite database (`backend/data/drainvision.db`)
- Seeds 12 realistic urban drainage locations, historical sensor readings, and sample alerts
- Generates 4 sample drainage PNG images in `backend/sample_images/`

### 2. Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

### 3. One-Command Launcher

From the project root on Windows PowerShell:

```powershell
.\start.ps1
```

Or on macOS/Linux:

```bash
./start.sh
```

- **Frontend App**: `http://127.0.0.1:5173`
- **Backend API**: `http://127.0.0.1:8000`
- **FastAPI Swagger Docs**: `http://127.0.0.1:8000/docs`

---

## Key REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/login` | Authenticate user and issue JWT |
| `POST` | `/api/auth/demo-login` | Instant Judge Demo login |
| `GET` | `/api/dashboard/summary` | KPIs, trends, zone summary, alerts |
| `GET/POST` | `/api/locations` | List or register drainage locations |
| `PUT/DELETE` | `/api/locations/{id}` | Update thresholds or remove location |
| `GET` | `/api/locations/{id}/history` | Historical sensor readings for a node |
| `GET` | `/api/sensors/readings` | Latest sensor telemetry packets |
| `POST` | `/api/sensors/simulate` | Advance sensor simulation scenario |
| `GET` | `/api/risk/locations` | ML flood risk + anomaly assessment for all sites |
| `POST` | `/api/risk/predict` | Interactive What-If ML risk prediction |
| `POST` | `/api/vision/analyze` | Upload JPG/JPEG/PNG for OpenCV screening |
| `POST` | `/api/vision/analyze-sample` | Run OpenCV screening on bundled sample image |
| `GET/PATCH` | `/api/alerts` | Filter alerts and acknowledge/resolve |
| `GET` | `/api/reports/download/pdf` | Download executive PDF report |
| `GET` | `/api/reports/download/csv` | Download telemetry & priorities CSV |
