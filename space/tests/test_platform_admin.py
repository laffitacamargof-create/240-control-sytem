# Panel de control e historial global (bases de datos y contrasenas).
import pytest
from fastapi.testclient import TestClient
from app import main


def test_platform_admin_create_chain_and_business_routes(monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    monkeypatch.setenv("CS240_SUPABASE_SYNC", "0")
    calls = []

    def fake_rpc(name, payload, session_token=None):
        calls.append((name, payload, session_token))
        if name == "cs240_platform_validate_session":
            return {"success": True, "admin_id": "admin-test"}
        if name == "cs240_platform_create_chain":
            return {"success": True, "chain_id": "chain-test", "chain_code": "CH-TEST",
                    "business_id": "business-test", "business_code": "B001"}
        if name == "cs240_platform_create_business":
            return {"success": True, "chain_id": payload["p_chain_id"],
                    "business_id": "business-new", "business_code": payload["p_code"]}
        raise AssertionError(f"Unexpected RPC: {name}")

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    headers = {"Authorization": "Bearer test-admin-session"}
    with TestClient(main.app) as client:
        created_chain = client.post("/api/platform/chains", headers=headers, json={
            "name": "Cadena de prueba",
            "login_username": "owner_test",
            "password": "A-password-longer-than-12",
            "business_name": "Negocio inicial",
            "business_code": "B001"
        })
        assert created_chain.status_code == 200, created_chain.text
        assert created_chain.json()["chain_id"] == "chain-test"

        created_business = client.post("/api/platform/businesses", headers=headers, json={
            "chain_id": "11111111-1111-4111-8111-111111111111",
            "name": "Segundo negocio",
            "code": "B002",
            "owner_username": "",  # payload exacto del boton Crear establecimiento del panel
            "owner_password": "Another-password-12"
        })
        assert created_business.status_code == 200, created_business.text
        assert created_business.json()["business_code"] == "B002"

    rpc_names = [call[0] for call in calls]
    assert rpc_names.count("cs240_platform_validate_session") == 2
    assert "cs240_platform_create_chain" in rpc_names
    assert "cs240_platform_create_business" in rpc_names


def test_platform_tenant_creation_rejects_short_passwords(monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    monkeypatch.setenv("CS240_SUPABASE_SYNC", "0")
    monkeypatch.setattr(main, "supabase_rpc", lambda name, payload, session_token=None: {"success": True})
    with TestClient(main.app) as client:
        headers = {"Authorization": "Bearer any"}
        response = client.post("/api/platform/chains", headers=headers, json={
            "name": "Cadena",
            "login_username": "owner_test",
            "password": "short",
            "business_name": "Negocio",
            "business_code": "B001"
        })
    assert response.status_code == 422


def test_panel_control_login_overview_storage_and_hard_delete(monkeypatch, tmp_path):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    monkeypatch.setenv("CS240_SUPABASE_SYNC", "0")
    monkeypatch.delenv("CS240_HF_DATA_TOKEN", raising=False)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    chain_id = "11111111-1111-4111-8111-111111111111"
    business_id = "22222222-2222-4222-8222-222222222222"
    calls = []
    def fake_rpc(name, payload, session_token=None):
        calls.append(name)
        if name == "cs240_platform_admin_login":
            assert payload["p_username"] == "panel de control"
            return {"success": True, "access_token": "panel-token",
                    "admin": {"username": "panel de control"}}
        if name == "cs240_platform_validate_session":
            return {"success": True, "admin_id": "admin-test", "username": "panel de control"}
        if name == "cs240_platform_overview":
            return {"success": True,
                    "storage": {"supabase": {"database_bytes": 14000000,
                                             "database_limit_bytes": 500000000,
                                             "database_available_bytes": 486000000}},
                    "chains": [{"id": chain_id, "name": "Cadena", "business_count": 1,
                                "supabase_bytes": 1859584}],
                    "businesses": [{"id": business_id, "chain_id": chain_id,
                                    "name": "Negocio", "supabase_bytes": 1859584}]}
        if name == "cs240_record_platform_audit":
            return {"success": True, "persisted": True}
        if name == "cs240_platform_audit_history":
            assert payload["p_token"] == "panel-token"
            return {"items": [{"created_at": "2027-01-02T10:04:42+00:00",
                               "action": "database.sync", "chain_name": "osniel2",
                               "business_name": "osniel 3",
                               "details": {"sync_version": 1, "size_bytes": 1859584}}],
                    "total": 1, "limit": 200, "offset": 0}
        if name == "cs240_platform_delete_chain":
            return {"success": True, "deleted": True, "businesses_deleted": 1}
        if name == "cs240_platform_reset_chain_password":
            assert payload["p_new_password"] == "123"
            return {"success": True, "updated_credentials": 4}
        raise AssertionError(name)
    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    with TestClient(main.app) as client:
        login = client.post("/api/auth/login", json={"username": "panel de control", "password": "franci1027"})
        assert login.status_code == 200, login.text
        assert login.json()["mode"] == "panel_control"
        headers = {"Authorization": "Bearer panel-token"}
        overview = client.get("/api/platform/overview", headers=headers)
        assert overview.status_code == 200, overview.text
        data = overview.json()
        assert data["storage"]["supabase"]["database_available_bytes"] == 486000000
        assert data["storage"]["huggingface"]["private_storage_available_bytes"] >= 0
        assert data["chains"][0]["supabase_bytes"] == 1859584
        assert "huggingface_bytes" in data["chains"][0]
        history = client.get("/api/platform/audit?limit=200", headers=headers)
        assert history.status_code == 200, history.text
        assert history.json()["items"][0]["action"] == "database.sync"
        assert history.json()["items"][0]["chain_name"] == "osniel2"
        reset = client.post(f"/api/platform/chains/{chain_id}/password",
                            headers=headers, json={"new_password": "123"})
        assert reset.status_code == 200, reset.text
        deleted = client.delete(f"/api/platform/chains/{chain_id}", headers=headers)
        assert deleted.status_code == 200, deleted.text
        assert deleted.json()["deleted"] is True
    html = (main.STATIC_DIR / "index.html").read_text(encoding="utf-8")
    assert "Panel de control" in html
    assert "Espacio Supabase" in html and "Espacio Hugging Face" in html
    assert "data-pc-action=\"delete\"" in html
    assert "Historial global" in html and "Base de datos actualizada" in html
    assert "Contraseña local cambiada" in html and "loadAudit();" in html


def test_panel_control_login_accepts_mobile_typing_variants(monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    monkeypatch.setenv("CS240_SUPABASE_SYNC", "0")
    attempts = []

    def fake_rpc(name, payload, session_token=None):
        if name == "cs240_record_platform_audit":
            return {"success": True, "persisted": True}
        assert name == "cs240_platform_admin_login"
        attempts.append((payload["p_username"], payload["p_password"]))
        if payload["p_password"] == "clave-exacta":
            return {"success": True, "access_token": "panel-token",
                    "admin": {"username": "panel de control"}}
        return {"error": "invalid"}

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    with TestClient(main.app) as client:
        response = client.post("/api/auth/login", json={
            "username": "  Panel   de   Control ",
            "password": "Clave-exacta ",
        })
        assert response.status_code == 200, response.text
        assert response.json()["mode"] == "panel_control"
        wrong = client.post("/api/auth/login", json={
            "username": "panel de control",
            "password": "otra-clave",
        })
        assert wrong.status_code == 401
    assert attempts[0][0] == "panel de control"
    assert ("panel de control", "clave-exacta") in attempts
