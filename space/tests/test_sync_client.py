import hashlib
from types import SimpleNamespace

import pytest

from desktop_sync import sync_client


def _response(payload, *, ok=True, status_code=200, text=""):
    return SimpleNamespace(
        ok=ok, status_code=status_code, text=text,
        json=lambda: payload
    )


def test_sync_upload_accepts_only_exact_server_acknowledgement(monkeypatch, tmp_path):
    snapshot = tmp_path / "data.CAB"
    payload = b"valid snapshot bytes"
    snapshot.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    captured = {}

    def fake_post(endpoint, data, headers, timeout):
        captured["endpoint"] = endpoint
        captured["body"] = data.read()
        captured["headers"] = headers
        captured["timeout"] = timeout
        return _response({
            "success": True, "sha256": digest, "size_bytes": len(payload),
            "sync_version": 2
        })

    monkeypatch.setattr(sync_client.requests, "post", fake_post)
    result = sync_client.upload("https://sync.example.test", "scoped-token", "activation-token", snapshot)

    assert result["sync_version"] == 2
    assert captured["endpoint"] == "https://sync.example.test"
    assert captured["body"] == payload
    assert captured["headers"]["X-Content-SHA256"] == digest
    assert captured["headers"]["Authorization"] == "Bearer scoped-token"
    assert captured["headers"]["X-CS240-Install-Activation"] == "activation-token"
    assert captured["timeout"] == (20, 900)


@pytest.mark.parametrize(
    "payload, message",
    [
        ({"success": True, "sha256": "0" * 64, "size_bytes": 3}, "SHA-256"),
        ({"success": True, "sha256": None, "size_bytes": 3}, "SHA-256"),
        ({"success": True, "sha256": hashlib.sha256(b"abc").hexdigest(), "size_bytes": 999}, "tamaño"),
        ({"success": False}, "no confirmó"),
    ],
)
def test_sync_upload_rejects_bad_server_acknowledgement(monkeypatch, tmp_path, payload, message):
    snapshot = tmp_path / "data.CAB"
    snapshot.write_bytes(b"abc")
    monkeypatch.setattr(
        sync_client.requests, "post",
        lambda *args, **kwargs: _response(payload)
    )
    with pytest.raises(RuntimeError, match=message):
        sync_client.upload("https://sync.example.test", "scoped-token", "activation-token", snapshot)


def test_sync_upload_retries_after_http_failure(monkeypatch, tmp_path):
    snapshot = tmp_path / "data.CAB"
    snapshot.write_bytes(b"abc")
    monkeypatch.setattr(
        sync_client.requests, "post",
        lambda *args, **kwargs: _response({}, ok=False, status_code=503, text="offline")
    )
    with pytest.raises(RuntimeError, match="HTTP 503"):
        sync_client.upload("https://sync.example.test", "scoped-token", "activation-token", snapshot)


def test_sync_upload_rejects_non_json_success_response(monkeypatch, tmp_path):
    snapshot = tmp_path / "data.CAB"
    snapshot.write_bytes(b"abc")

    class InvalidJson:
        ok = True
        status_code = 200
        text = "not json"

        @staticmethod
        def json():
            raise ValueError("invalid json")

    monkeypatch.setattr(sync_client.requests, "post", lambda *args, **kwargs: InvalidJson())
    with pytest.raises(RuntimeError, match="JSON válida"):
        sync_client.upload("https://sync.example.test", "scoped-token", "activation-token", snapshot)

def test_setup_uses_guided_wizard_and_saves_only_server_provisioned_credentials(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from desktop_sync import setup_wizard

    cab = tmp_path / "data.CAB"
    cab.write_bytes(b"test CAB placeholder")
    provisioned = {
        "cab": str(cab), "endpoint": sync_client.DEFAULT_ENDPOINT,
        "token": "server-generated-sync-token", "activation_token": "cloud-activation-token",
        "last_sha256": "", "business_id": "business-123", "chain_id": "chain-456",
        "business_name": "Tienda Central"
    }
    monkeypatch.setattr(setup_wizard, "run_setup_wizard", lambda endpoint, activate: provisioned)
    saved = {}
    monkeypatch.setattr(sync_client, "save_config", lambda config: saved.update(config))

    sync_client.setup(SimpleNamespace(endpoint=None, license_endpoint=None))

    assert saved["token"] == "server-generated-sync-token"
    assert saved["activation_token"] == "cloud-activation-token"
    assert saved["business_id"] == "business-123"
    assert saved["chain_id"] == "chain-456"
    assert saved["cab"] == str(cab.resolve())
    assert "license" not in saved
    assert "username" not in saved
    assert "password" not in saved


def test_setup_wizard_provision_requests_use_activation_header_and_no_user_credentials(monkeypatch):
    from desktop_sync import setup_wizard
    captured = {}

    def fake_request(method, url, json, headers, timeout):
        captured.update({"method":method,"url":url,"json":json,"headers":headers})
        return _response({"success":True,"chains":[]})

    monkeypatch.setattr(setup_wizard.requests, "request", fake_request)
    result = setup_wizard._request("/api/desktop/provision/chains", "activation-secret")
    assert result["success"] is True
    assert captured["method"] == "GET"
    assert captured["headers"]["X-CS240-Install-Activation"] == "activation-secret"
    assert "Authorization" not in captured["headers"]
    assert "username" not in (captured["json"] or {})


def test_load_config_rejects_legacy_install_without_cloud_activation(monkeypatch, tmp_path):
    config_file = tmp_path / "sync-config.dpapi"
    config_file.write_bytes(b"encrypted-placeholder")
    monkeypatch.setattr(sync_client, "config_path", lambda: config_file)
    monkeypatch.setattr(
        sync_client, "unprotect",
        lambda data: b'{"cab":"C:/data.CAB","endpoint":"https://sync","token":"old-token"}'
    )
    with pytest.raises(RuntimeError, match="no tiene una licencia"):
        sync_client.load_config()

