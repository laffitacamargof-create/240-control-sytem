from types import SimpleNamespace
import hashlib

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

import app.main as main


def _owner_request():
    return SimpleNamespace(state=SimpleNamespace(supabase_token="owner-session-token"))


def test_owner_can_issue_scoped_ai_grant_without_storing_plaintext(monkeypatch):
    calls = []

    def fake_rpc(name, payload, session_token=None):
        calls.append((name, payload, session_token))
        return {"success": True, "token_id": "ai-grant-1"}

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    result = main.admin_issue_ai_token(
        main.AiTokenCreateIn(
            label="Asistente de inventario",
            scopes=["read:catalog", "read:inventory"],
            expires_days=30,
        ),
        _owner_request(),
    )

    assert result["token"].startswith("240ai_")
    assert result["warning"]
    name, payload, session = calls[0]
    assert name == "cs240_issue_ai_token"
    assert session == "owner-session-token"
    assert payload["p_token_hash"] == hashlib.sha256(result["token"].encode()).hexdigest()
    assert payload["p_token_hash"] != result["token"]
    assert payload["p_scopes"] == ["read:catalog", "read:inventory"]


def test_owner_cannot_issue_unknown_ai_scopes(monkeypatch):
    called = False

    def fake_rpc(*args, **kwargs):
        nonlocal called
        called = True
        return {"success": True}

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    with pytest.raises(HTTPException) as error:
        main.admin_issue_ai_token(
            main.AiTokenCreateIn(
                label="Unsafe assistant",
                scopes=["write:database"],
                expires_days=30,
            ),
            _owner_request(),
        )
    assert error.value.status_code == 400
    assert called is False


def test_owner_can_list_and_revoke_ai_grants(monkeypatch):
    calls = []

    def fake_rpc(name, payload, session_token=None):
        calls.append((name, payload, session_token))
        if name == "cs240_list_ai_tokens":
            return {"tokens": [{"id": "grant-1", "label": "Inventory AI"}]}
        if name == "cs240_revoke_ai_token":
            return {"success": True}
        raise AssertionError(name)

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    listed = main.admin_list_ai_tokens(_owner_request())
    revoked = main.admin_revoke_ai_token("grant-1", _owner_request())

    assert listed["tokens"][0]["id"] == "grant-1"
    assert revoked["success"] is True
    assert calls[0][0] == "cs240_list_ai_tokens"
    assert calls[1][0] == "cs240_revoke_ai_token"
    assert calls[1][1]["p_token_id"] == "grant-1"


def test_mcp_gateway_uses_forwarded_ai_bearer_instead_of_space_token(monkeypatch, tmp_path):
    business_id = "business-ai-test"
    business_dir = tmp_path / "businesses" / business_id
    business_dir.mkdir(parents=True)
    business_db = business_dir / "controlsystem240.sqlite3"

    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    monkeypatch.setattr(main, "DB_PATH", business_db)
    main._REQUEST_DB_PATH.set(None)
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")
    main.init_db()

    seen_hashes = []

    def fake_rpc(name, payload, session_token=None):
        if name == "cs240_validate_ai_token":
            seen_hashes.append(payload["p_token_hash"])
            return {
                "valid": True,
                "token_id": "grant-1",
                "business_id": business_id,
                "scopes": ["read:catalog"],
                "label": "Inventory assistant",
            }
        if name == "cs240_log_ai_access":
            return {"success": True}
        raise AssertionError(name)

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    monkeypatch.setattr(main, "ensure_business_database_loaded", lambda business_id, session_token=None: True, raising=False)
    ai_token = "240ai_gateway_test"
    with TestClient(main.app) as client:
        response = client.post(
            "/mcp",
            headers={
                "Authorization": "Bearer private-space-gateway-token",
                "X-CS240-User-Authorization": "Bearer " + ai_token,
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "list_business_data_tables", "arguments": {}},
            },
        )

    assert response.status_code == 200, response.text
    assert response.json()["result"]["isError"] is False
    assert seen_hashes == [hashlib.sha256(ai_token.encode()).hexdigest()]
    main._REQUEST_DB_PATH.set(None)


def test_revoke_reports_when_grant_was_not_revoked(monkeypatch):
    def fake_rpc(name, payload, session_token=None):
        assert name == "cs240_revoke_ai_token"
        assert payload["p_token_id"] == "missing-grant"
        assert session_token == "owner-session-token"
        return {"success": False}

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    with pytest.raises(HTTPException) as error:
        main.admin_revoke_ai_token("missing-grant", _owner_request())

    assert error.value.status_code == 409
    assert "no existe" in error.value.detail


def test_owner_can_issue_permanent_read_only_ai_grant(monkeypatch):
    calls = []

    def fake_rpc(name, payload, session_token):
        calls.append((name, payload, session_token))
        return {"success": True, "token_id": "ai-grant-permanent", "expires_at": None, "permanent": True}

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    result = main.admin_issue_ai_token(
        main.AiTokenCreateIn(
            label="IA permanente",
            scopes=["read:dashboard", "read:catalog"],
            permanent=True,
        ),
        _owner_request(),
    )

    assert result["token"].startswith("240ai_")
    assert calls[0][0] == "cs240_issue_ai_token"
    assert calls[0][1]["p_expires_at"] is None
    assert calls[0][1]["p_scopes"] == ["read:dashboard", "read:catalog"]


def test_ai_connector_ui_offers_permanent_revokable_option():
    from pathlib import Path

    html = (Path(__file__).resolve().parents[1] / "static" / "index.html").read_text(encoding="utf-8")
    assert 'value="permanent">Sin caducidad (permanente, revocable manualmente)' in html
    assert "permanent:$('cs240AiExpiry').value==='permanent'" in html
    assert "'Sin caducidad'" in html


def test_revoke_post_route_and_visible_confirmation(monkeypatch):
    """Regresión: Revocar no funcionaba en el teléfono.

    La interfaz usa POST .../revoke (DELETE se pierde en algunos
    clientes/pasarelas móviles), la confirmación no caduca a los 10 s y
    el resultado se muestra junto a la lista de conexiones.
    """
    calls = []

    def fake_rpc(name, payload, session_token):
        calls.append((name, payload, session_token))
        return {"success": True}

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    result = main.admin_revoke_ai_token_post("grant-1", _owner_request())
    assert result["success"] is True
    assert calls == [("cs240_revoke_ai_token", {"p_token_id": "grant-1"}, "owner-session-token")]

    routes = {(route.path, tuple(sorted(getattr(route, "methods", None) or []))) for route in main.app.routes}
    assert ("/api/admin/ai-tokens/{token_id}/revoke", ("POST",)) in routes
    assert ("/api/admin/ai-tokens/{token_id}", ("DELETE",)) in routes

    from pathlib import Path

    html = (Path(__file__).resolve().parents[1] / "static" / "index.html").read_text(encoding="utf-8")
    assert "ai-tokens/'+encodeURIComponent(id)+'/revoke',{method:'POST'}" in html  # panel de control (2027-01-01)
    assert "cs240AiRevokeStatus" in html
    assert "La confirmación no caduca" in html
    assert "},10000)" not in html.split("data-ai-revoke")[1].split("</script>")[0]
    assert "Autorización revocada. Esa IA ya no puede consultar el establecimiento del negocio." in html


def test_ai_connector_durations_and_help_match():
    from pathlib import Path

    html = (Path(__file__).resolve().parents[1] / "static" / "index.html").read_text(encoding="utf-8")
    for days in (7, 30, 60, 90):
        assert (f'value="{days}">{days} días' in html
                or f'value="{days}" selected>{days} días' in html)
    assert 'value="permanent">Sin caducidad (permanente, revocable manualmente)' in html
    assert "puede vencer a los 7, 30, 60 o 90 días, o quedarse <strong>sin caducidad</strong>" in html
    assert "365 días" not in html
    assert main.AiTokenCreateIn(label="IA", scopes=["read:dashboard"], expires_days=90).expires_days == 90
    assert main.AiTokenCreateIn(label="IA", scopes=["read:dashboard"], permanent=True).permanent is True
