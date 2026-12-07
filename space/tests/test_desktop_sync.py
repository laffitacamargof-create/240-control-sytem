import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from app import main


def test_desktop_sync_validates_imports_and_registers_business_snapshot(monkeypatch, tmp_path):
    source = Path(main.ACCESS_DB_PATH)
    if not source.is_file():
        import pytest
        pytest.skip("data.CAB is not mounted in this test environment")
    business_id = str(uuid.uuid4())
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    monkeypatch.setenv("CS240_HF_DATA_TOKEN", "test-private-dataset-token")
    monkeypatch.setenv("CS240_DATA_REPO_ID", "owner/private-dataset")
    calls = []

    class FakeHfApi:
        def __init__(self, token=None):
            assert token == "test-private-dataset-token"

        def upload_file(self, **kwargs):
            calls.append(("upload", kwargs["path_in_repo"], kwargs["repo_id"]))

        def file_exists(self, **kwargs):
            return True

    import huggingface_hub
    monkeypatch.setattr(huggingface_hub, "HfApi", FakeHfApi)

    def fake_rpc(name, payload, session_token=None):
        if name == "cs240_validate_desktop_sync_token":
            assert payload["p_token"] == "desktop-test-token"
            return {"success": True, "business_id": business_id}
        if name == "cs240_register_business_database":
            assert payload["p_sync_token"] == "desktop-test-token"
            assert len(payload["p_sha256"]) == 64
            assert payload["p_size_bytes"] > 0
            return {"success": True, "sync_version": 1}
        raise AssertionError(f"Unexpected RPC: {name}")

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    cab_bytes = source.read_bytes()
    headers = {
        "Authorization": "Bearer desktop-test-token",
        "Content-Type": "application/octet-stream"
    }
    with TestClient(main.app) as client:
        response = client.post("/api/desktop/sync", headers=headers, content=cab_bytes)

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["success"] is True
    assert result["business_id"] == business_id
    assert result["sync_version"] == 1
    assert result["table_count"] == 43
    assert result["database_snapshot"]["persisted"] is True
    uploaded_paths = [path for _, path, _ in calls]
    assert f"businesses/{business_id}/data.CAB" in uploaded_paths
    assert any(path.startswith(f"businesses/{business_id}/database/") and path.endswith(".sqlite3.gz") for path in uploaded_paths)
    assert f"businesses/{business_id}/database/manifest.json" in uploaded_paths
    assert all(repo == "owner/private-dataset" for _, _, repo in calls)
    imported_db = tmp_path / "businesses" / business_id / "controlsystem240.sqlite3"
    assert imported_db.is_file()

def test_web_business_data_write_routes_are_blocked(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    with TestClient(main.app) as client:
        attempts = [
            ("POST", "/api/products", {"name": "No debe crearse", "price": 1}),
            ("POST", "/api/sales", {"items": [{"product_id": 1, "quantity": 1}]}),
            ("POST", "/api/original/sales", {}),
            ("PUT", "/api/original/products/1", {}),
            ("DELETE", "/api/original/products/1", None),
            ("POST", "/api/original/expenses", {}),
            ("POST", "/api/original/stock-docs/receipts", {}),
            ("POST", "/api/admin/database/restore", {}),
        ]
        for method, path, payload in attempts:
            response = client.request(method, path, json=payload)
            assert response.status_code == 403, (method, path, response.status_code, response.text)
            assert "solo lectura" in response.json()["detail"].lower()


def test_web_database_backup_and_restore_helpers_are_disabled(monkeypatch):
    calls = []
    monkeypatch.setattr(main, "supabase_rpc", lambda *args, **kwargs: calls.append(args) or {"success": True})
    assert main.persist_database("business-session", force=True) is False
    assert main.restore_database_from_supabase("business-session") is False
    assert calls == []

def test_web_ui_hides_business_data_editing_controls():
    html = (Path(main.__file__).resolve().parents[1] / "static" / "index.html").read_text(encoding="utf-8")
    assert "#newButton,#editorVeil{display:none!important}" in html
    assert "Modo de solo lectura" in html
    assert "['backup','restore'].includes(item.id)" in html
    assert "Base empresarial en solo lectura" in html

