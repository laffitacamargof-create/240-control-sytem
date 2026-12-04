import os
import app.main as main
from fastapi.testclient import TestClient


def test_mcp_initialize_and_tool_discovery(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "mcp.sqlite3")
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    main.init_db()
    with TestClient(main.app) as client:
        initialized = client.post("/mcp", json={
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-03-26"}
        })
        assert initialized.status_code == 200
        assert initialized.json()["result"]["serverInfo"]["name"] == "240-control-system"
        discovered = client.post("/mcp", json={
            "jsonrpc": "2.0", "id": 2, "method": "tools/list"
        })
        assert discovered.status_code == 200
        names = {tool["name"] for tool in discovered.json()["result"]["tools"]}
        assert {"get_dashboard", "list_business_data_tables",
                "query_business_table", "get_original_business_report"} <= names


def test_mcp_table_query_paginates_without_truncating(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "mcp-pages.sqlite3")
    main.init_db()
    with main.db() as connection:
        connection.execute("CREATE TABLE _legacy_import_state (source_path TEXT, fingerprint TEXT, imported_at TEXT)")
        connection.execute("CREATE TABLE legacy__MCP_Test (Id INTEGER, Label TEXT)")
        connection.executemany(
            "INSERT INTO legacy__MCP_Test(Id, Label) VALUES(?, ?)",
            [(i, f"row-{i}") for i in range(1, 6)]
        )
    first = main._mcp_query_table("MCP_Test", offset=0, limit=2)
    second = main._mcp_query_table("MCP_Test", offset=2, limit=2)
    third = main._mcp_query_table("MCP_Test", offset=4, limit=2)
    assert first["total"] == 5
    assert [row["Id"] for row in first["rows"] + second["rows"] + third["rows"]] == [1, 2, 3, 4, 5]
    assert first["has_more"] is True
    assert second["has_more"] is True
    assert third["has_more"] is False


def test_web_cannot_mutate_original_business_data(monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    with TestClient(main.app) as client:
        response = client.post("/api/original/products", json={})
        assert response.status_code == 405
        assert "solo lectura" in response.json()["detail"].lower()


def test_mcp_ai_token_is_business_scoped_and_requires_tool_scope(monkeypatch, tmp_path):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "session.sqlite3")

    def fake_rpc(function_name, payload, session_token=None):
        assert function_name == "cs240_validate_ai_token"
        assert len(payload["p_token_hash"]) == 64
        return {
            "valid": True, "token_id": "token-1",
            "business_id": "business-1", "scopes": ["read:catalog"],
            "label": "External AI"
        }

    monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
    with TestClient(main.app) as client:
        response = client.post(
            "/mcp",
            headers={"Authorization": "Bearer 240ai_example-secret"},
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                  "params": {"name": "get_dashboard", "arguments": {}}}
        )
        assert response.status_code == 200
        assert response.json()["result"]["isError"] is True
        assert "read:dashboard" in response.json()["result"]["content"][0]["text"]


def test_original_detailed_report_returns_all_pages(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "reports.sqlite3")
    main.init_db()
    with main.db() as connection:
        connection.executescript("""
        CREATE TABLE legacy__Ventas (IdVenta TEXT, Fecha TEXT, Inventariada TEXT, Departamento TEXT);
        CREATE TABLE legacy__Ventas_Detalle (IdVenta TEXT, IdCartaTecnica TEXT, Cantidad TEXT, PVenta TEXT);
        CREATE TABLE legacy__Departamentos (IdDpto TEXT, Departamento TEXT);
        CREATE TABLE legacy__CartasTecnicas (IdCartaTecnica TEXT, Codigo TEXT, Nombre TEXT);
        """)
        connection.execute("INSERT INTO legacy__Departamentos VALUES('1','Principal')")
        for i in range(1, 6):
            connection.execute("INSERT INTO legacy__CartasTecnicas VALUES(?,?,?)", (str(i), f"C{i}", f"Producto {i}"))
            connection.execute("INSERT INTO legacy__Ventas VALUES(?,?,?,?)", (str(i), f"2026-01-{i:02d}", "True", "1"))
            connection.execute("INSERT INTO legacy__Ventas_Detalle VALUES(?,?,?,?)", (str(i), str(i), "1", "10"))
    first = main._original_report_page("ventas-periodo-detallado", year=2026, month=1, offset=0, limit=2)
    second = main._original_report_page("ventas-periodo-detallado", year=2026, month=1, offset=2, limit=2)
    third = main._original_report_page("ventas-periodo-detallado", year=2026, month=1, offset=4, limit=2)
    ids = [row["IdVenta"] for page in (first, second, third) for row in page["rows"]]
    assert first["total"] == 5
    assert ids == ["5", "4", "3", "2", "1"]
    assert third["has_more"] is False
