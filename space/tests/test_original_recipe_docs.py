from fastapi.testclient import TestClient
from app import main


def test_recipe_consumption_documents_are_read_only_on_web(tmp_path, monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "recipe-docs.sqlite3")
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    with TestClient(main.app) as client:
        assert client.get("/api/original/recipes").status_code == 200
        assert client.get("/api/original/stock").status_code == 200
        for doc_type in ("mermas-ct", "cuentas-casa"):
            response = client.post("/api/original/recipe-docs/" + doc_type, json={
                "department_id": 1, "notes": "web read-only test",
                "items": [{"recipe_id": 1, "quantity": 0.001}]
            })
            assert response.status_code == 403
