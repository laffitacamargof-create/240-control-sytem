from fastapi.testclient import TestClient
from app import main


def test_recipes_are_visible_but_create_update_delete_are_desktop_only(tmp_path, monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "recipes.sqlite3")
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    with TestClient(main.app) as client:
        assert client.get("/api/original/products?active=true").status_code == 200
        assert client.get("/api/original/departments").status_code == 200
        assert client.get("/api/original/recipes").status_code == 200
        assert client.post("/api/original/recipes", json={"name": "blocked"}).status_code == 403
        assert client.put("/api/original/recipes/1", json={"name": "blocked"}).status_code == 403
        assert client.delete("/api/original/recipes/1").status_code == 403
