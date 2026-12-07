import io
import subprocess
import sys
import time
import httpx
from PIL import Image


def wait_for_server(base_url: str, proc: subprocess.Popen, timeout: float = 20.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            out = proc.stdout.read() if proc.stdout else ""
            raise RuntimeError(f"Server exited early ({proc.returncode}):\n{out}")
        try:
            r = httpx.get(f"{base_url}/api/health", timeout=2.0)
            if r.status_code == 200:
                return
        except Exception:
            pass
        time.sleep(0.4)
    raise RuntimeError("Backend server did not become ready within timeout.")


def run_e2e():
    base_url = "http://127.0.0.1:8011"
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8011"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        wait_for_server(base_url, proc)
        print("1. Server ready & /api/health OK", flush=True)

        with httpx.Client(base_url=base_url, timeout=15.0) as client:
            # Auth
            r = client.post("/api/auth/demo-login")
            assert r.status_code == 200, r.text
            token = r.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            r = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
            assert r.status_code == 200, r.text
            print("2. Auth /login & /demo-login OK", flush=True)

            # Dashboard
            r = client.get("/api/dashboard/summary", headers=headers)
            assert r.status_code == 200, r.text
            dash = r.json()
            assert dash["kpis"]["total_locations"] >= 12
            print(f"3. Dashboard OK ({dash['kpis']['total_locations']} locations, health={dash['kpis']['system_health_index']})", flush=True)

            # Locations CRUD + history
            r = client.get("/api/locations", headers=headers)
            assert r.status_code == 200, r.text
            assert len(r.json()) >= 12

            new_loc = {
                "code": "DRN-TEST-99",
                "name": "Test Verification Drain",
                "zone": "Test Zone",
                "latitude": 12.9711,
                "longitude": 77.5901,
                "drain_depth_cm": 150,
                "warning_threshold_cm": 80,
                "critical_threshold_cm": 110,
                "rainfall_threshold_mm": 35,
                "blockage_status": "Clear",
                "blockage_score": 15,
                "sensor_status": "Online",
                "current_water_level_cm": 40,
                "current_rainfall_mm": 12,
                "description": "Integration test location",
            }
            r = client.post("/api/locations", json=new_loc, headers=headers)
            assert r.status_code == 201, r.text
            created_id = r.json()["id"]

            r = client.put(f"/api/locations/{created_id}", json={"warning_threshold_cm": 75}, headers=headers)
            assert r.status_code == 200, r.text
            assert r.json()["warning_threshold_cm"] == 75

            r = client.get(f"/api/locations/{created_id}/history", headers=headers)
            assert r.status_code == 200, r.text
            assert len(r.json()) >= 1
            print("4. Location CRUD & history OK", flush=True)

            # Sensor simulation
            r = client.post("/api/sensors/simulate", json={"scenario": "rain_surge", "intensity": 1.2}, headers=headers)
            assert r.status_code == 200, r.text
            sim_res = r.json()
            assert sim_res["updated_locations"] >= 12

            r = client.get("/api/sensors/readings", headers=headers)
            assert r.status_code == 200, r.text
            assert len(r.json()) > 0
            print(f"5. Sensor simulation OK (new_alerts={sim_res['new_alerts_generated']}, anomalies={sim_res['anomalies_detected']})", flush=True)

            # Risk prediction
            r = client.get("/api/risk/locations", headers=headers)
            assert r.status_code == 200, r.text
            assert len(r.json()) >= 12

            r = client.post(
                "/api/risk/predict",
                json={
                    "water_level_cm": 128,
                    "drain_depth_cm": 150,
                    "rainfall_mm_hr": 65,
                    "recent_delta_cm": 14,
                    "blockage_score": 78,
                    "historical_avg_level_cm": 40,
                },
                headers=headers,
            )
            assert r.status_code == 200, r.text
            pred = r.json()
            assert pred["risk_level"] == "High"
            assert pred["risk_score"] >= 70
            assert pred["anomaly_detected"] is True
            print(f"6. Risk prediction & IsolationForest OK (score={pred['risk_score']}, anomaly={pred['anomaly_detected']})", flush=True)

            # Vision analysis
            r = client.get("/api/vision/samples", headers=headers)
            assert r.status_code == 200, r.text
            assert len(r.json()) == 4

            r = client.post("/api/vision/analyze-sample", data={"filename": "sample_severe_clog.png"}, headers=headers)
            assert r.status_code == 200, r.text
            assert r.json()["confidence_supported"] is False

            buf = io.BytesIO()
            Image.new("RGB", (320, 240), color=(90, 100, 95)).save(buf, format="PNG")
            buf.seek(0)
            r = client.post(
                "/api/vision/analyze",
                files={"file": ("upload_test.png", buf, "image/png")},
                headers=headers,
            )
            assert r.status_code == 200, r.text
            assert r.json()["confidence_supported"] is False

            r = client.post(
                "/api/vision/analyze",
                files={"file": ("bad.txt", io.BytesIO(b"hello"), "text/plain")},
                headers=headers,
            )
            assert r.status_code == 400
            print("7. Vision OpenCV upload, sample analysis & validation OK", flush=True)

            # Alerts
            r = client.get("/api/alerts", headers=headers)
            assert r.status_code == 200, r.text
            alerts = r.json()
            assert len(alerts) > 0
            r = client.patch(f"/api/alerts/{alerts[0]['id']}", json={"status": "Acknowledged"}, headers=headers)
            assert r.status_code == 200, r.text
            assert r.json()["status"] == "Acknowledged"
            print("8. Alerts list & acknowledge OK", flush=True)

            # Reports CSV + PDF
            r = client.get("/api/reports/preview", headers=headers)
            assert r.status_code == 200, r.text

            r = client.get("/api/reports/download/csv", headers=headers)
            assert r.status_code == 200, r.text
            assert "DrainVision AI" in r.text

            r = client.get("/api/reports/download/pdf", headers=headers)
            assert r.status_code == 200, r.text
            assert r.content.startswith(b"%PDF")
            print(f"9. Reports CSV & PDF download OK (PDF bytes={len(r.content)})", flush=True)

            # Cleanup test location
            r = client.delete(f"/api/locations/{created_id}", headers=headers)
            assert r.status_code == 200, r.text

            # Swagger
            r = client.get("/docs")
            assert r.status_code == 200
            print("10. Swagger /docs OK", flush=True)

        print("ALL_E2E_BACKEND_TESTS_PASSED", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    run_e2e()
