import app.main as main
from fastapi.testclient import TestClient


def test_health_and_dashboard(tmp_path, monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "test.sqlite3")
    monkeypatch.setattr(main, "ACCESS_DB_PATH", tmp_path / "not-mounted.CAB")
    with TestClient(main.app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        dashboard = client.get("/api/dashboard")
        assert dashboard.status_code == 200
        if main.ACCESS_DB_PATH.is_file():
            assert dashboard.json()["source"] == "data.CAB"
            assert dashboard.json()["products"] == sum(
                1 for product in client.get("/api/original/products").json() if product["active"]
            )
        else:
            assert dashboard.json()["products"] == 0


def test_web_business_api_rejects_business_data_writes(tmp_path, monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "readonly.sqlite3")
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    with TestClient(main.app) as client:
        assert client.get("/api/products").status_code == 200
        assert client.get("/api/sales").status_code == 200
        product_write = client.post("/api/products", json={
            "code": "TEST-240", "name": "Producto de prueba",
            "category": "Pruebas", "unit": "unidad", "price": 12.5, "stock": 5
        })
        sale_write = client.post("/api/sales", json={
            "payment_method": "cash", "items": []
        })
        assert product_write.status_code == 403
        assert "solo lectura" in product_write.json()["detail"].lower()
        assert sale_write.status_code == 403
