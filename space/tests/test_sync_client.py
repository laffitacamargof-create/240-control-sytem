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

def test_setup_verifies_cloud_license_and_never_saves_password(monkeypatch, tmp_path):
    from types import SimpleNamespace

    cab = tmp_path / "data.CAB"
    cab.write_bytes(b"test CAB placeholder")
    entered = iter(["license-entered-by-user", "business-sync-token-" + ("b" * 64)])
    monkeypatch.setattr(sync_client.getpass, "getpass", lambda prompt: next(entered))
    posted = {}

    def fake_post(endpoint, json, headers, timeout):
        posted.update({"endpoint": endpoint, "json": json, "headers": headers, "timeout": timeout})
        return _response({
            "success": True, "activation_token": "activation-" + ("a" * 64)
        })

    monkeypatch.setattr(sync_client.requests, "post", fake_post)
    saved = {}
    monkeypatch.setattr(sync_client, "save_config", lambda config: saved.update(config))

    sync_client.setup(SimpleNamespace(
        cab=str(cab), endpoint=None, license_endpoint=None
    ))

    assert posted["endpoint"] == sync_client.DEFAULT_LICENSE_ENDPOINT
    assert posted["json"] == {"license": "license-entered-by-user"}
    assert saved["token"] == "business-sync-token-" + ("b" * 64)
    assert saved["activation_token"] == "activation-" + ("a" * 64)
    assert "license" not in saved
    assert saved["cab"] == str(cab.resolve())


def test_setup_stops_when_cloud_rejects_license(monkeypatch, tmp_path):
    from types import SimpleNamespace

    cab = tmp_path / "data.CAB"
    cab.write_bytes(b"test CAB placeholder")
    prompts = []
    monkeypatch.setattr(
        sync_client.getpass, "getpass",
        lambda prompt: prompts.append(prompt) or "incorrect-license"
    )
    monkeypatch.setattr(
        sync_client.requests, "post",
        lambda *args, **kwargs: _response({}, ok=False, status_code=403)
    )
    saved = []
    monkeypatch.setattr(sync_client, "save_config", lambda config: saved.append(config))

    with pytest.raises(RuntimeError, match="no pudo verificarse"):
        sync_client.setup(SimpleNamespace(cab=str(cab), endpoint=None, license_endpoint=None))

    assert len(prompts) == 1
    assert saved == []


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

