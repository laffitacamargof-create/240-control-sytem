import json
from datetime import datetime, timezone

from app import platform_audit


class FakeApi:
    uploaded = []
    files = []

    def __init__(self, token=None):
        self.token = token

    def upload_file(self, **kwargs):
        self.uploaded.append(kwargs)
        self.files.append(kwargs["path_in_repo"])

    def list_repo_files(self, **kwargs):
        return list(self.files)


def test_platform_audit_writes_immutable_secret_scrubbed_event(monkeypatch):
    FakeApi.uploaded = []
    FakeApi.files = []
    monkeypatch.setenv("CS240_DATA_REPO_ID", "owner/private-dataset")
    monkeypatch.setenv("CS240_HF_DATA_TOKEN", "test-token")
    fixed = datetime(2026, 12, 5, 12, 30, tzinfo=timezone.utc)

    first = platform_audit.write_platform_audit(
        "admin-1", "root", "chain.create",
        {"p_name": "Cadena Uno", "p_password": "DO_NOT_STORE", "p_token": "SECRET"},
        api_factory=FakeApi, now=fixed,
    )
    second = platform_audit.write_platform_audit(
        "admin-1", "root", "business.create",
        {"business_code": "B-001"}, api_factory=FakeApi, now=fixed,
    )

    assert first["persisted"] is True
    assert second["persisted"] is True
    assert first["event_id"] != second["event_id"]
    assert len(FakeApi.uploaded) == 2
    saved = json.loads(FakeApi.uploaded[0]["path_or_fileobj"].getvalue())
    assert saved["details"] == {"name": "Cadena Uno"}
    assert "DO_NOT_STORE" not in str(saved)
    assert "SECRET" not in str(saved)


def test_platform_audit_lists_latest_events(monkeypatch, tmp_path):
    monkeypatch.setenv("CS240_DATA_REPO_ID", "owner/private-dataset")
    monkeypatch.setenv("CS240_HF_DATA_TOKEN", "test-token")
    FakeApi.files = [
        "businesses/id/data.CAB",
        "platform/audit/2026/12/04/older.json",
        "platform/audit/2026/12/05/newer.json",
    ]

    def download(**kwargs):
        target = tmp_path / kwargs["filename"].split("/")[-1]
        target.write_text(json.dumps({"event_id": target.stem, "action": "chain.create"}))
        return str(target)

    result = platform_audit.list_platform_audit(
        limit=1, offset=0, api_factory=FakeApi, download_fn=download
    )
    assert result["total"] == 2
    assert len(result["items"]) == 1
    assert result["items"][0]["event_id"] == "newer"
