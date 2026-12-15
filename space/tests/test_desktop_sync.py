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

    uploaded = {}

    class FakeHfApi:
        def __init__(self, token=None):
            assert token == "test-private-dataset-token"

        def upload_file(self, **kwargs):
            calls.append(("upload", kwargs["path_in_repo"], kwargs["repo_id"]))
            uploaded["bytes"] = Path(kwargs["path_or_fileobj"]).read_bytes()

        def file_exists(self, **kwargs):
            return True

    import huggingface_hub
    monkeypatch.setattr(huggingface_hub, "HfApi", FakeHfApi)

    def fake_hf_hub_download(repo_id, repo_type, filename, token, force_download, local_dir):
        assert repo_id == "owner/private-dataset"
        assert repo_type == "dataset"
        assert token == "test-private-dataset-token"
        assert force_download is True
        target = Path(local_dir) / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(uploaded["bytes"])
        return str(target)

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", fake_hf_hub_download)

    def fake_rpc(name, payload, session_token=None):
        if name == "cs240_validate_desktop_sync_token":
            assert payload["p_token"] == "desktop-test-token"
            assert payload["p_activation_token"] == "activation-test-token"
            return {"success": True, "business_id": business_id}
        if name == "cs240_register_business_database":
            assert payload["p_sync_token"] == "desktop-test-token"
            assert payload["p_activation_token"] == "activation-test-token"
            assert len(payload["p_sha256"]) == 64
            assert payload["p_size_bytes"] > 0
            return {"success": True, "sync_version": 1}
        raise AssertionError(f"Unexpected RPC: {name}")

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    cab_bytes = source.read_bytes()
    headers = {
        "Authorization": "Bearer desktop-test-token",
        "X-CS240-Install-Activation": "activation-test-token",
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


def test_desktop_sync_rejects_declared_sha_mismatch(monkeypatch, tmp_path):
    business_id = str(uuid.uuid4())
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    monkeypatch.setattr(main, "supabase_rpc", lambda name, payload, session_token=None: (
        {"success": True, "business_id": business_id}
        if name == "cs240_validate_desktop_sync_token" else {"success": True}))
    headers = {"Authorization": "Bearer desktop-test-token",
               "X-CS240-Install-Activation": "activation-test-token",
               "Content-Type": "application/octet-stream",
               "X-Content-SHA256": "0" * 64}
    with TestClient(main.app) as client:
        response = client.post("/api/desktop/sync", headers=headers, content=b"data-cab-bytes")
    assert response.status_code == 400
    assert "SHA-256" in response.json()["detail"]
