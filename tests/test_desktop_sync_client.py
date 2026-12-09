from types import SimpleNamespace

from desktop_sync import sync_client


class FakeResponse:
    ok = True
    status_code = 200

    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return self.payload


def test_activate_license_returns_activation_token_without_storing_license(monkeypatch):
    calls = []

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse({"success": True, "activation_token": "a" * 64})

    monkeypatch.setattr(sync_client.requests, "post", fake_post)
    token = sync_client.activate_license("one-time-license", "https://activation.invalid")

    assert token == "a" * 64
    assert calls[0][0] == "https://activation.invalid"
    assert calls[0][1]["json"] == {"license": "one-time-license"}


def test_upload_sends_install_activation_header(monkeypatch, tmp_path):
    snapshot = tmp_path / "data.CAB"
    snapshot.write_bytes(b"synthetic Access snapshot")
    calls = []

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse({"success": True, "sync_version": 1, "sha256": sync_client.sha256_file(snapshot), "size_bytes": snapshot.stat().st_size})

    monkeypatch.setattr(sync_client.requests, "post", fake_post)
    result = sync_client.upload(
        "https://sync.invalid",
        "desktop-sync-token",
        "install-activation-token",
        snapshot,
    )

    assert result["success"] is True
    headers = calls[0][1]["headers"]
    assert headers["Authorization"] == "Bearer desktop-sync-token"
    assert headers["X-CS240-Install-Activation"] == "install-activation-token"
    assert headers["X-Content-SHA256"] == sync_client.sha256_file(snapshot)


def test_upload_refuses_to_send_without_activation_token(tmp_path):
    snapshot = tmp_path / "data.CAB"
    snapshot.write_bytes(b"synthetic Access snapshot")

    try:
        sync_client.upload("https://sync.invalid", "sync-token", "", snapshot)
    except RuntimeError as exc:
        assert "activación" in str(exc).lower()
    else:
        raise AssertionError("Expected missing activation token to be rejected")
