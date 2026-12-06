from fastapi.testclient import TestClient
from app import main


def test_document_detail_routes_handle_missing_legacy_tables_safely(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "document-details.sqlite3")
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    with TestClient(main.app) as client:
        assert client.get("/api/original/recipe-docs/cuentas-casa").status_code == 200
        assert client.get("/api/original/recipe-docs/mermas-ct").status_code == 200
        assert client.get("/api/original/stock-docs/salidas").status_code == 200
        assert client.get("/api/original/stock-docs/mermas").status_code == 200
        assert client.get("/api/original/stock-docs/transferencias").status_code == 200

        assert client.get("/api/original/recipe-docs/cuentas-casa/1").status_code == 404
        assert client.get("/api/original/stock-docs/salidas/1").status_code == 404
        assert client.get("/api/original/recipe-docs/cuentas-casa?month=13").status_code == 400
        assert client.get("/api/original/stock-docs/salidas?month=0").status_code == 400
        assert client.get("/api/original/recipe-docs/unknown").status_code == 404
        assert client.get("/api/original/stock-docs/unknown").status_code == 404
