from fastapi.testclient import TestClient
from app import main


def test_pos_is_queryable_and_missing_web_sale_return_is_not_found(tmp_path, monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "pos.sqlite3")
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    with TestClient(main.app) as client:
        assert client.get("/api/original/recipes").status_code == 200
        assert client.get("/api/original/pos").status_code == 200
        sale = client.post("/api/original/pos", json={
            "total_cash": 10, "total_transfer": 0,
            "items": [{"code": "1", "quantity": 1, "unit_price": 10}]
        })
        returned = client.post("/api/original/pos/1/return", json={
            "total_cash": 5, "total_transfer": 0,
            "items": [{"code": "1", "quantity": 0.5}]
        })
        assert sale.status_code == 403
        assert returned.status_code == 403
