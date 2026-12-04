from fastapi.testclient import TestClient
from app import main


def test_cash_count_api_saves_and_reloads_original_record(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "tenant.sqlite3")
    monkeypatch.setattr(main, "ACCESS_DB_PATH", tmp_path / "missing-demo.cab")
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    monkeypatch.setenv("CS240_SUPABASE_SYNC", "0")
    with TestClient(main.app) as client:
        with main.db() as connection:
            connection.execute("""
                CREATE TABLE legacy__Ventas_BilletesMonedas (
                    IdVenta TEXT, B5000CUP TEXT, B2000CUP TEXT, B1000CUP TEXT,
                    B500CUP TEXT, B200CUP TEXT, B100CUP TEXT, B50CUP TEXT,
                    B20CUP TEXT, B10CUP TEXT, B5CUP TEXT, B3CUP TEXT,
                    B1CUP TEXT, USDCantidad TEXT, TC TEXT
                )
            """)
        payload = {
            "id_venta": 0, "expected_cash": 15000,
            "B5000CUP": 1, "B2000CUP": 2, "B1000CUP": 0, "B500CUP": 1,
            "B200CUP": 0, "B100CUP": 0, "B50CUP": 0, "B20CUP": 0,
            "B10CUP": 0, "B5CUP": 0, "B3CUP": 0, "B1CUP": 0,
            "USDCantidad": 10, "TC": 300
        }
        saved = client.post("/api/original/reports/arqueo-cup", json=payload)
        assert saved.status_code == 200, saved.text
        assert saved.json()["saved"] is True
        assert saved.json()["difference"] == 2500
        loaded = client.get("/api/original/reports/arqueo-cup?id_venta=0&expected_cash=15000")
        assert loaded.status_code == 200, loaded.text
        assert loaded.json()["saved"] is True
        assert loaded.json()["counts"]["B5000CUP"] == "1"
        assert loaded.json()["counted_total"] == 12500
