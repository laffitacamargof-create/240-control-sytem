from pathlib import Path
from fastapi.testclient import TestClient
from app import main

ROOT = Path(__file__).resolve().parents[2]
BIZ = "11111111-1111-4111-8111-111111111111"

def test_ai_y_sincronizador_fuera_de_ajustes_y_en_panel():
    html = (ROOT / "space/static/index.html").read_text(encoding="utf-8")
    settings = html.split('id="settingsScreen"', 1)[1].split('<nav class="menubar"', 1)[0]
    assert "Conectores de IA" not in settings
    assert "Abrir sincronizador de escritorio" not in settings
    assert 'id="cs240PcToolBusiness"' in html
    assert 'id="cs240PcOpenAi"' in html and 'id="cs240PcOpenDesktop"' in html
    assert "platform/" in html and "/ai-tokens" in html

def test_panel_ai_y_desktop_endpoints(monkeypatch):
    calls = []
    def fake_rpc(name, payload, session_token=None):
        calls.append(name)
        if name == "cs240_platform_validate_session":
            return {"success": True, "admin_id": "admin-test"}
        if name == "cs240_platform_list_ai_tokens":
            return {"success": True, "tokens": []}
        if name == "cs240_platform_issue_ai_token":
            return {"success": True, "id": "tok-1"}
        if name in ("cs240_platform_revoke_ai_token", "cs240_platform_revoke_desktop_token"):
            return {"success": True}
        if name == "cs240_platform_issue_desktop_token":
            return {"success": True, "token_id": "dt-1", "sync_token": "secreto"}
        raise AssertionError(name)
    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    h = {"Authorization": "Bearer <redacted>"}
    with TestClient(main.app) as client:
        assert client.get(f"/api/platform/businesses/{BIZ}/ai-tokens", headers=h).status_code == 200
        r = client.post(f"/api/platform/businesses/{BIZ}/ai-tokens", headers=h,
                        json={"label": "IA prueba", "scopes": ["read:dashboard"], "permanent": True})
        assert r.status_code == 200 and r.json()["token"]
        assert client.post(f"/api/platform/ai-tokens/{BIZ}/revoke", headers=h).status_code == 200
        r = client.post(f"/api/platform/businesses/{BIZ}/desktop-sync-token", headers=h,
                        json={"label": "PC prueba"})
        assert r.status_code == 200 and r.json()["sync_token"] == "secreto"
        assert client.post(f"/api/platform/desktop-sync-token/{BIZ}/revoke", headers=h).status_code == 200
        # Sin sesion de panel no se emite nada
        assert client.post(f"/api/platform/businesses/{BIZ}/ai-tokens",
                           json={"label": "IA prueba", "scopes": ["read:dashboard"]}).status_code == 401
