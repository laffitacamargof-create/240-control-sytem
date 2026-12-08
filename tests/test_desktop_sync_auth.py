from fastapi.testclient import TestClient

from app import main


def test_desktop_sync_rejects_missing_install_activation(monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")
    calls = []

    def fake_rpc(function_name, payload, session_token=None):
        calls.append((function_name, payload, session_token))
        return {"success": True, "business_id": "35f740e3-5d3e-49db-b26e-0fa7ca84b8c0"}

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    response = TestClient(main.app).post(
        "/api/desktop/sync",
        headers={"Authorization": "Bearer test-sync-token"},
        content=b"",
    )

    assert response.status_code == 401
    assert "activación" in response.json()["detail"].lower()
    assert calls == []


def test_desktop_sync_passes_install_activation_to_database_validation(monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")
    calls = []

    def fake_rpc(function_name, payload, session_token=None):
        calls.append((function_name, payload, session_token))
        return {"success": True, "business_id": "35f740e3-5d3e-49db-b26e-0fa7ca84b8c0"}

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    response = TestClient(main.app).post(
        "/api/desktop/sync",
        headers={
            "Authorization": "Bearer test-sync-token",
            "X-CS240-Install-Activation": "test-install-activation-token",
        },
        content=b"",
    )

    # The empty body is rejected by the route after middleware validation.
    assert response.status_code == 413
    assert calls[0][0] == "cs240_validate_desktop_sync_token"
    assert calls[0][1] == {
        "p_token": "test-sync-token",
        "p_activation_token": "test-install-activation-token",
    }


def test_database_registration_payload_includes_both_credentials():
    payload = main.desktop_database_registration_payload(
        "desktop-sync-token",
        "install-activation-token",
        {"sha256": "a" * 64, "size_bytes": 4096},
    )

    assert payload == {
        "p_sync_token": "desktop-sync-token",
        "p_activation_token": "install-activation-token",
        "p_sha256": "a" * 64,
        "p_size_bytes": 4096,
    }
