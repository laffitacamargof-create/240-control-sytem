from fastapi.testclient import TestClient
from app import main


def test_products_and_stock_documents_are_read_only_on_web(tmp_path, monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "stockdocs.sqlite3")
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    with TestClient(main.app) as client:
        assert client.get("/api/original/departments").status_code == 200
        assert client.get("/api/original/products").status_code == 200
        assert client.get("/api/original/stock").status_code == 200
        assert client.post("/api/original/products", json={"name": "blocked"}).status_code == 403
        for doc_type in ("mermas", "transferencias", "salidas", "ajustes"):
            response = client.post("/api/original/stock-docs/" + doc_type, json={
                "department_id": 1, "notes": "blocked",
                "items": [{"code": 1, "quantity": 0.1}]
            })
            assert response.status_code == 403
