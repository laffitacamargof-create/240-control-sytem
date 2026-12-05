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
    monkeypatch.setenv("CS240_DATA_DIR", str(tmp_path))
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
    assert calls == [("upload", f"businesses/{business_id}/data.CAB", "owner/private-dataset")]
    imported_db = tmp_path / "businesses" / business_id / "controlsystem240.sqlite3"
    assert imported_db.is_file()
