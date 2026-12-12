from fastapi.testclient import TestClient
import app.main as main


def test_web_session_is_validated_from_supabase_not_worker_local_sqlite(monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")
    calls = []

    def fake_rpc(function_name, payload, session_token=None):
        calls.append((function_name, payload, session_token))
        assert function_name == "cs240_get_web_session_context"
        return {
            "valid": True,
            "user_id": "user-123",
            "username": "mi primer negocio",
            "role": "owner",
            "admin": True,
            "business_id": "35f740e3-5d3e-49db-b26e-0fa7ca84b8c0",
            "selected_business_id": None,
        }

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    with TestClient(main.app) as client:
        response = client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer persistent-session-token"},
        )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["authenticated"] is True
    assert body["user"]["username"] == "mi primer negocio"
    assert body["business_selected"] is False
    assert calls == [("cs240_get_web_session_context", {}, "persistent-session-token")]


def test_web_session_without_token_is_rejected_clearly(monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")
    with TestClient(main.app) as client:
        response = client.get("/api/auth/me")
    assert response.status_code == 401
    assert "Inicie sesión nuevamente" in response.json()["detail"]
