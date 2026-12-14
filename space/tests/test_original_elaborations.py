from fastapi.testclient import TestClient
from app import main


def test_elaborations_are_visible_but_not_writable_from_web(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "elaborations.sqlite3")
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    with TestClient(main.app) as client:
        assert client.get("/api/original/departments").status_code == 200
        assert client.get("/api/original/stock").status_code == 200
        assert client.get("/api/original/elaborations").status_code == 200
        response = client.post("/api/original/elaborations", json={
            "output_code": 1, "department_id": 1, "output_quantity": 1,
            "items": []
        })
        assert response.status_code == 405
        assert "solo lectura" in response.json()["detail"].lower()
