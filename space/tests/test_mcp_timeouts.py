import app.main as main
from fastapi.testclient import TestClient


def test_mcp_query_table_no_cuenta_todo_el_catalogo(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "mcp.sqlite3")
    main.init_db()
    with main.db() as connection:
        connection.execute("CREATE TABLE legacy__Productos (Codigo INTEGER, Nombre TEXT)")
        connection.executemany(
            "INSERT INTO legacy__Productos VALUES(?, ?)",
            [(i, f"producto-{i}") for i in range(186)],
        )
    def catalogo_prohibido():
        raise AssertionError("query_business_table no debe contar las 43 tablas")
    monkeypatch.setattr(main, "_mcp_table_catalog", catalogo_prohibido)
    result = main._mcp_query_table("Productos", offset=0, limit=250)
    assert result["total"] == 186
    assert len(result["rows"]) == 186


def test_mcp_ia_valida_una_sola_vez_sin_rpc_de_sesion(monkeypatch, tmp_path):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "session.sqlite3")
    main.init_db()
    calls = []
    def fake_rpc(function_name, payload, session_token=None):
        calls.append(function_name)
        assert function_name in {"cs240_validate_ai_token", "cs240_log_ai_access"}
        if function_name == "cs240_validate_ai_token":
            return {"valid": True, "token_id": "t1", "business_id": "business-1",
                    "scopes": ["read:dashboard"], "label": "IA prueba"}
        return {"success": True}
    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    ensure = getattr(main, "_ensure_business_db_loaded", None)
    if ensure is not None:
        monkeypatch.setattr(main, "_ensure_business_db_loaded", lambda business_id: True)
    monkeypatch.setattr(main, "ensure_business_database_loaded", lambda business_id, session_token=None: True, raising=False)
    with TestClient(main.app) as client:
        response = client.post(
            "/mcp", headers={"Authorization": "Bearer token-ia-prueba"},
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                  "params": {"name": "get_dashboard", "arguments": {}}},
        )
    assert response.status_code == 200
    assert response.json()["result"]["isError"] is False
    assert calls.count("cs240_validate_ai_token") == 1
    assert "cs240_get_context_settings" not in calls


def test_stock_productos_agrupa_por_producto_186(monkeypatch):
    rows = []
    for dept in (1, 2):
        for code in range(1, 188):
            rows.append({"department_id": dept, "department": f"D{dept}", "code": code,
                         "name": f"P{code}", "stock": 1.0, "stock_value": 2.0,
                         "active": code != 187})
    monkeypatch.setattr(main, "original_report", lambda *a, **k: list(rows))
    result = main._original_report_page("stock-productos", limit=250)
    assert result["total"] == 186
    assert result["totals"] == {"stock": 372.0, "stock_value": 744.0}


def test_totales_mcp_periodos_y_submayor(monkeypatch):
    datos = {
        "ventas-periodo": [{"Documentos": 14, "Importe": 100.0, "Extracciones": 30.0, "TOTAL": 70.0}],
        "compras-periodo": [{"Documentos": 18, "Importe": 200.0, "Unidades": 50.0}],
        "salidas-periodo": [{"Documentos": 12, "Valor": 40.0, "Unidades": 9.0}],
        "submayor": [{"Cantidad": 10.0, "Saldo": 10.0}, {"Cantidad": -3.0, "Saldo": 7.0}],
    }
    monkeypatch.setattr(main, "original_report", lambda tipo, **k: list(datos[tipo]))
    assert main._original_report_page("ventas-periodo")["totals"] == {
        "Documentos": 14.0, "Importe": 100.0, "Extracciones": 30.0, "TOTAL": 70.0}
    assert main._original_report_page("compras-periodo")["totals"]["Importe"] == 200.0
    assert main._original_report_page("salidas-periodo")["totals"]["Valor"] == 40.0
    assert main._original_report_page("submayor")["totals"] == {"Cantidad": 7.0, "Saldo": 7.0}


def test_mcp_submayor_sin_codigo_o_departamento_error_claro(monkeypatch, tmp_path):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "submayor.sqlite3")
    main.init_db()
    with TestClient(main.app) as client:
        for arguments in ({"report_type": "submayor"},
                          {"report_type": "submayor", "code": 2},
                          {"report_type": "submayor", "department_id": 1}):
            response = client.post("/mcp", json={
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "get_original_business_report",
                           "arguments": arguments},
            })
            assert response.status_code == 200
            result = response.json()["result"]
            assert result["isError"] is True
            text = result["content"][0]["text"]
            assert "requiere código de producto y departamento" in text
            assert "Error interno" not in text
