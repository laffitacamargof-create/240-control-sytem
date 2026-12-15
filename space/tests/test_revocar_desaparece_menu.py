"""Regresión (Franci, 2026-12-15): al revocar un conector de IA tiene que
desaparecer del menú de conexiones, no quedarse listado como «Revocado»,
igual en web y en la aplicación móvil (misma interfaz)."""
from pathlib import Path
from types import SimpleNamespace

import app.main as main

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "static" / "index.html").read_text(encoding="utf-8")


def test_menu_solo_muestra_conexiones_activas():
    # La lista filtra las revocadas antes de pintarlas.
    assert "const active=rows.filter(item=>!(item.revoked||item.revoked_at||item.status==='revoked'));" in HTML
    assert "$('cs240AiTokens').innerHTML=active.map(item=>{" in HTML
    # Ya no se pinta ninguna fila «Revocado» con el botón deshabilitado.
    assert "(revoked?'Revocado':'Activo')" not in HTML
    assert "· Activo</small>" in HTML


def test_al_revocar_la_fila_desaparece_y_se_avisa():
    assert "const rowEl=b.closest('.ai-token-row');if(rowEl)rowEl.remove();" in HTML
    assert "La conexión desapareció del menú" in HTML
    # Ayuda actualizada con el comportamiento nuevo.
    assert "la conexión desaparece del menú de conexiones" in HTML


def test_servidor_no_lista_las_revocadas(monkeypatch):
    def fake_rpc(name, payload, session_token):
        assert name == "cs240_list_ai_tokens"
        return {"tokens": [
            {"id": "1", "label": "Activa", "revoked": False},
            {"id": "2", "label": "Revocada flag", "revoked": True},
            {"id": "3", "label": "Revocada fecha", "revoked_at": "2026-12-15T00:00:00Z"},
            {"id": "4", "label": "Revocada estado", "status": "revoked"},
            {"id": "5", "label": "Permanente activa", "permanent": True},
        ]}

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    request = SimpleNamespace(state=SimpleNamespace(supabase_token="owner-session-token"))
    result = main.admin_list_ai_tokens(request)
    assert [row["id"] for row in result["tokens"]] == ["1", "5"]
