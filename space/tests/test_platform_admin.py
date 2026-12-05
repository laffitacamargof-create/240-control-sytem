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
            "owner_username": "owner_second",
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
