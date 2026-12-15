from fastapi.testclient import TestClient
from app import main


def test_report_session_is_recovered_after_ephemeral_database_restart(tmp_path, monkeypatch):
    business_id = "2b3c7b9e-1a2d-4f55-8c77-1d2e3f4a5b6c"
    token = "valid-supabase-business-session"
    calls = []

    monkeypatch.setattr(main, "DB_PATH", tmp_path / "controlsystem240.sqlite3")
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")

    def fake_supabase_rpc(function_name, payload, session_token=None):
        calls.append((function_name, session_token))
        if function_name == "cs240_validate_ai_token":
            # IA primero en /api/v1: un token de usuario no valida como IA
            # y se recupera despues como sesion.
            return {"valid": False}
        if function_name == "cs240_get_context_settings":
            assert session_token == token
            return {
                "business_id": business_id,
                "can_manage_business": True,
                "can_manage_chain": False,
            }
        raise AssertionError("Unexpected RPC: " + function_name)

    monkeypatch.setattr(main, "supabase_rpc", fake_supabase_rpc)
    monkeypatch.setattr(main, "original_report", lambda *args, **kwargs: [{"period": "2026-12"}])

    with TestClient(main.app) as client:
        response = client.get(
            "/api/v1/reports/ventas-periodo",
            headers={"Authorization": "Bearer " + token},
        )

    assert response.status_code == 200
    assert response.json()["rows"] == [{"period": "2026-12"}]
    assert calls == [("cs240_validate_ai_token", None), ("cs240_get_context_settings", token)]


def test_report_still_rejects_requests_without_a_session(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "controlsystem240.sqlite3")
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")

    with TestClient(main.app) as client:
        response = client.get("/api/v1/reports/ventas-periodo")

    assert response.status_code == 401
