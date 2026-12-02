from fastapi.testclient import TestClient
from app.main import app

def test_health_contract():
    with TestClient(app) as c:
        r=c.get("/api/health")
        assert r.status_code==200 and r.json()["status"]=="ok"

def test_dashboard_contract():
    with TestClient(app) as c:
        r=c.get("/api/dashboard")
        assert r.status_code==200
        assert {"products","sales_count","sales_total","stock_units"} <= set(r.json())
