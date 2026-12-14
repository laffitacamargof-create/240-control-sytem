"""Alta del sincronizador autorizada solo por la licencia general."""
import uuid

from fastapi.testclient import TestClient
from app import main


ACTIVATION = "a" * 64
HEADERS = {"x-cs240-install-activation": ACTIVATION}


def test_onboard_chains_requires_activation(monkeypatch):
    monkeypatch.setattr(main, "supabase_rpc", lambda *a, **k: {"success": True, "chains": []})
    with TestClient(main.app) as client:
        assert client.get("/api/desktop/onboard/chains").status_code == 401
        response = client.get("/api/desktop/onboard/chains", headers=HEADERS)
        assert response.status_code == 200
        assert response.json() == {"success": True, "chains": []}


def test_onboard_creates_business_in_new_chain_without_platform_session(monkeypatch):
    calls = []

    def fake_rpc(name, payload, session_token=None):
        calls.append((name, payload))
        return {
            "success": True,
            "chain_id": str(uuid.uuid4()),
            "business_id": str(uuid.uuid4()),
            "business_code": "B-TEST",
            "sync_token": "t" * 64,
        }

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    with TestClient(main.app) as client:
        response = client.post("/api/desktop/onboard", headers=HEADERS, json={
            "mode": "new",
            "chain_name": "Cadena de prueba",
            "business_name": "Negocio de prueba",
            "business_code": "",
            "label": "240Sync Negocio de prueba",
        })
    assert response.status_code == 200
    assert response.json()["sync_token"] == "t" * 64
    name, payload = calls[0]
    assert name == "cs240_desktop_onboard_license"
    assert payload["p_activation_token"] == ACTIVATION
    assert payload["p_business_code"] == ""
    # La cuenta local nunca llega al servidor.
    assert not any("local" in key for key in payload)  # la cuenta local nunca llega; la contraseña de cadena sí


def test_onboard_existing_chain_requires_chain_id(monkeypatch):
    monkeypatch.setattr(main, "supabase_rpc", lambda *a, **k: {"success": True})
    with TestClient(main.app) as client:
        response = client.post("/api/desktop/onboard", headers=HEADERS, json={
            "mode": "existing",
            "business_name": "Negocio de prueba",
        })
    assert response.status_code == 400
