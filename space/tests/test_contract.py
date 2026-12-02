import app.main as main
from fastapi.testclient import TestClient

def test_health_and_dashboard(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "test.sqlite3")
    with TestClient(main.app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        dashboard = client.get("/api/dashboard")
        assert dashboard.status_code == 200
        if main.ACCESS_DB_PATH.is_file():
            assert dashboard.json()["source"] == "data.CAB"
            assert dashboard.json()["products"] == sum(1 for p in client.get("/api/original/products").json() if p["active"])
        else:
            assert dashboard.json()["products"] == 0

def test_product_sale_and_stock_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "sales.sqlite3")
    with TestClient(main.app) as client:
        product = client.post("/api/products", json={
            "code": "TEST-240", "name": "Producto de prueba",
            "category": "Pruebas", "unit": "unidad", "price": 12.5, "stock": 5
        })
        assert product.status_code == 201, product.text
        pid = product.json()["id"]

        sale = client.post("/api/sales", json={
            "payment_method": "cash", "items": [{"product_id": pid, "quantity": 2}]
        })
        assert sale.status_code == 201, sale.text
        assert sale.json()["total"] == 25.0

        inventory = client.get("/api/products").json()
        assert inventory[0]["stock"] == 3

        oversell = client.post("/api/sales", json={
            "payment_method": "cash", "items": [{"product_id": pid, "quantity": 4}]
        })
        assert oversell.status_code == 409
        assert client.get("/api/sales").json()[0]["total"] == 25.0
