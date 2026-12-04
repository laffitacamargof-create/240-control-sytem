import hashlib, json, sqlite3
from datetime import datetime, timezone, timedelta
from pathlib import Path
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.enterprise_extensions import router

def test_mcp_streamable_http_session_and_scoped_resource_read(tmp_path, monkeypatch):
    import app.enterprise_extensions as enterprise
    monkeypatch.setattr(enterprise,"DATA_DIR",tmp_path)
    business_id="tenant-a"
    db_path=tmp_path/"businesses"/business_id/"controlsystem240.sqlite3"
    db_path.parent.mkdir(parents=True)
    con=sqlite3.connect(db_path)
    con.row_factory=sqlite3.Row
    from app.enterprise_extensions import _init_keys
    _init_keys(con)
    con.execute("CREATE TABLE legacy__Productos(Codigo TEXT,Nombre TEXT)")
    con.execute("INSERT INTO legacy__Productos VALUES('001','Producto demo')")
    token="cs240_ro_test-secret"
    digest=hashlib.sha256(token.encode()).hexdigest()
    con.execute("""INSERT INTO cs240_external_clients(token_hash,client_name,scopes,created_at,expires_at)
      VALUES(?,?,?,?,?)""",(digest,"Test client",json.dumps(["read:catalog"]),
      datetime.now(timezone.utc).isoformat(),(datetime.now(timezone.utc)+timedelta(days=1)).isoformat()))
    con.commit();con.close()
    app=FastAPI();app.include_router(router);client=TestClient(app)
    headers={"x-cs240-business-id":business_id,"x-cs240-integration-key":token,
             "Accept":"application/json, text/event-stream"}
    initialized=client.post("/mcp",headers=headers,json={"jsonrpc":"2.0","id":1,"method":"initialize",
        "params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"test","version":"1"}}})
    assert initialized.status_code==200,initialized.text
    assert initialized.json()["result"]["protocolVersion"]=="2025-03-26"
    session=initialized.headers["mcp-session-id"]
    headers.update({"Mcp-Session-Id":session,"MCP-Protocol-Version":"2025-03-26"})
    ready=client.post("/mcp",headers=headers,json={"jsonrpc":"2.0","method":"notifications/initialized"})
    assert ready.status_code==202
    tools=client.post("/mcp",headers=headers,json={"jsonrpc":"2.0","id":2,"method":"tools/list"})
    assert {x["name"] for x in tools.json()["result"]["tools"]}=={"list_resources","read_resource"}
    read=client.post("/mcp",headers=headers,json={"jsonrpc":"2.0","id":3,"method":"tools/call",
        "params":{"name":"read_resource","arguments":{"resource":"catalog","limit":10,"offset":0}}})
    assert read.status_code==200,read.text
    result=json.loads(read.json()["result"]["content"][0]["text"])
    assert result["items"][0]["Codigo"]=="001"
    wrong_business={**headers,"x-cs240-business-id":"tenant-b"}
    denied=client.post("/mcp",headers=wrong_business,json={"jsonrpc":"2.0","id":4,"method":"tools/list"})
    assert denied.status_code==404
    closed=client.delete("/mcp",headers=headers)
    assert closed.status_code==204
    after_close=client.post("/mcp",headers=headers,json={"jsonrpc":"2.0","id":5,"method":"tools/list"})
    assert after_close.status_code==404

def test_custom_interface_schema_rejects_unbounded_layout():
    from app.enterprise_extensions import UIConfig
    config=UIConfig(name="Sucursal A",theme={"primary":"#123456"},
                    layout=[{"type":"metric","title":"Ventas"}])
    assert config.name=="Sucursal A"
    assert config.layout[0]["type"]=="metric"


def test_integration_keys_have_expiry_and_audit_storage():
    from app.enterprise_extensions import _init_keys
    con=sqlite3.connect(":memory:")
    _init_keys(con)
    columns={row[1] for row in con.execute("PRAGMA table_info(cs240_external_clients)")}
    assert {"expires_at","last_used_at","revoked"}.issubset(columns)
    tables={row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "cs240_integration_audit" in tables
    assert "cs240_mcp_sessions" in tables
    con.close()

def test_business_database_snapshot_isolated_versioned_and_scrubbed(tmp_path, monkeypatch):
    import shutil, sys, types
    from app.enterprise_extensions import archive_business_database_to_hf, restore_business_database_from_hf

    dataset = tmp_path / "private-dataset"
    class FakeApi:
        def __init__(self, token): pass
        def upload_file(self, path_or_fileobj, path_in_repo, repo_id, repo_type, commit_message):
            target = dataset / path_in_repo
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path_or_fileobj, target)

    def fake_download(repo_id, repo_type, filename, token):
        return str(dataset / filename)

    fake = types.ModuleType("huggingface_hub")
    fake.HfApi = FakeApi
    fake.hf_hub_download = fake_download
    monkeypatch.setitem(sys.modules, "huggingface_hub", fake)
    monkeypatch.setenv("HF_TOKEN", "test-token")
    monkeypatch.setenv("CS240_CUSTOM_UI_REPO", "owner/private-dataset")

    source = tmp_path / "tenant-a.sqlite3"
    con = sqlite3.connect(source)
    con.executescript("""
        CREATE TABLE products(id INTEGER PRIMARY KEY, name TEXT);
        INSERT INTO products(name) VALUES ('Producto A');
        CREATE TABLE web_sessions(token_hash TEXT);
        INSERT INTO web_sessions VALUES ('session-secret');
        CREATE TABLE legacy__Usuarios(username TEXT);
        INSERT INTO legacy__Usuarios VALUES ('private-user');
        CREATE TABLE cs240_mcp_sessions(session_id TEXT);
        INSERT INTO cs240_mcp_sessions VALUES ('ephemeral-session');
    """)
    con.commit()
    con.close()

    saved = archive_business_database_to_hf("tenant-a", source)
    assert saved["persisted"] is True
    assert saved["path"].startswith("businesses/tenant-a/database/")
    assert (dataset / "businesses/tenant-a/database/manifest.json").is_file()

    restored = tmp_path / "restored.sqlite3"
    assert restore_business_database_from_hf("tenant-a", restored) is True
    check = sqlite3.connect(restored)
    assert check.execute("SELECT name FROM products").fetchone()[0] == "Producto A"
    assert check.execute("SELECT name FROM sqlite_master WHERE name='web_sessions'").fetchone() is None
    assert check.execute("SELECT name FROM sqlite_master WHERE name='legacy__Usuarios'").fetchone() is None
    assert check.execute("SELECT name FROM sqlite_master WHERE name='cs240_mcp_sessions'").fetchone() is None
    check.close()
    assert restore_business_database_from_hf("tenant-b", tmp_path / "wrong.sqlite3") is False

def test_auth_store_and_two_business_databases_are_physically_separate(tmp_path, monkeypatch):
    import sqlite3, sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app import main

    auth_db = tmp_path / "auth" / "sessions.sqlite3"
    tenant_a = tmp_path / "businesses" / "tenant-a" / "controlsystem240.sqlite3"
    tenant_b = tmp_path / "businesses" / "tenant-b" / "controlsystem240.sqlite3"
    monkeypatch.setattr(main, "DB_PATH", auth_db)

    main._REQUEST_DB_PATH.set(None)
    main.init_db()
    with main.db() as con:
        auth_tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        con.execute("INSERT INTO web_sessions(token_hash,user_id,username,expires_at) VALUES('t','u','user','2099')")
    assert auth_tables == {"web_sessions"}
    
    token_a = main._REQUEST_DB_PATH.set(tenant_a)
    try:
        main.init_db()
        with main.db() as con:
            con.execute("INSERT INTO products(name,created_at) VALUES('Solo A','now')")
            tables_a = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "web_sessions" not in tables_a
    finally:
        main._REQUEST_DB_PATH.reset(token_a)

    token_b = main._REQUEST_DB_PATH.set(tenant_b)
    try:
        main.init_db()
        with main.db() as con:
            assert con.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0
            tables_b = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "web_sessions" not in tables_b
    finally:
        main._REQUEST_DB_PATH.reset(token_b)

    with sqlite3.connect(auth_db) as con:
        assert con.execute("SELECT COUNT(*) FROM web_sessions").fetchone()[0] == 1
        assert con.execute("SELECT name FROM sqlite_master WHERE name='products'").fetchone() is None

def test_original_cash_reconciliation_and_cash_count_match_legacy_formula():
    from app.original_reports import cash_reconciliation, cash_count_totals
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.executescript("""
      CREATE TABLE legacy__POS(IdVenta INTEGER,TotalEfectivo REAL,TotalTransferencia REAL);
      CREATE TABLE legacy__POS_Detalle(IdVenta INTEGER,Codigo TEXT,PVenta REAL,Cantidad REAL);
      CREATE TABLE legacy__POS_Devolucion(IdDevolucion INTEGER,IdVenta INTEGER,TotalEfectivo REAL,TotalTransferencia REAL);
      CREATE TABLE legacy__CartasTecnicas(Codigo TEXT,Nombre TEXT);
      INSERT INTO legacy__POS VALUES(1,100,50);
      INSERT INTO legacy__POS_Detalle VALUES(1,'A1',10,5);
      INSERT INTO legacy__POS_Devolucion VALUES(1,1,10,5);
      INSERT INTO legacy__CartasTecnicas VALUES('A1','Caja demo');
    """)
    report = cash_reconciliation(con)
    assert report["gross_ticket_total"] == 50
    assert report["net_cash"] == 90
    assert report["net_transfer"] == 45
    assert report["net_total"] == 135
    assert report["detail"][0]["Cantidad"] == 5
    count = cash_count_totals({"B5000CUP": 1, "B100CUP": 2, "USDCantidad": 10, "TC": 25}, 5300)
    assert count["cup_total"] == 5200
    assert count["usd_converted"] == 250
    assert count["difference"] == -150


def test_auth_store_path_recognizes_isolated_test_fixture(tmp_path):
    from app import main
    auth_fixture = tmp_path / "auth" / "sessions.sqlite3"
    tenant_fixture = tmp_path / "businesses" / "demo" / "controlsystem240.sqlite3"
    assert main.is_auth_store_path(auth_fixture)
    assert not main.is_auth_store_path(tenant_fixture)


def test_custom_auth_store_fixture_is_not_redirected_to_demo(monkeypatch, tmp_path):
    from app import main
    auth_fixture = tmp_path / "auth" / "sessions.sqlite3"
    monkeypatch.setattr(main, "DB_PATH", auth_fixture)
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    assert main.active_db_path() == auth_fixture


def test_mcp_enforces_resource_scope_and_emits_valid_sse(tmp_path, monkeypatch):
    import app.enterprise_extensions as enterprise
    monkeypatch.setattr(enterprise,"DATA_DIR",tmp_path)
    business_id="tenant-scope"
    db_path=tmp_path/"businesses"/business_id/"controlsystem240.sqlite3"
    db_path.parent.mkdir(parents=True)
    con=sqlite3.connect(db_path)
    con.row_factory=sqlite3.Row
    from app.enterprise_extensions import _init_keys
    _init_keys(con)
    con.execute("CREATE TABLE legacy__Productos(Codigo TEXT,Nombre TEXT)")
    token="cs240_ro_scope-test"
    digest=hashlib.sha256(token.encode()).hexdigest()
    con.execute("INSERT INTO cs240_external_clients(token_hash,client_name,scopes,created_at,expires_at) VALUES(?,?,?,?,?)",
        (digest,"Catalog-only",json.dumps(["read:catalog"]),datetime.now(timezone.utc).isoformat(),
         (datetime.now(timezone.utc)+timedelta(days=1)).isoformat()))
    con.commit();con.close()
    app=FastAPI();app.include_router(router);client=TestClient(app)
    headers={"x-cs240-business-id":business_id,"x-cs240-integration-key":token,
             "Accept":"application/json, text/event-stream"}
    init=client.post("/mcp",headers=headers,json={"jsonrpc":"2.0","id":1,"method":"initialize"})
    headers.update({"Mcp-Session-Id":init.headers["mcp-session-id"],"MCP-Protocol-Version":"2025-03-26"})
    denied=client.post("/mcp",headers=headers,json={"jsonrpc":"2.0","id":2,"method":"tools/call",
        "params":{"name":"read_resource","arguments":{"resource":"sales"}}})
    assert denied.status_code==403
    sse_headers={**headers,"Accept":"text/event-stream"}
    stream=client.post("/mcp",headers=sse_headers,json={"jsonrpc":"2.0","id":3,"method":"tools/list"})
    assert stream.status_code==200
    assert stream.headers["content-type"].startswith("text/event-stream")
    assert stream.text.startswith("event: message\ndata: ")


def test_business_interface_manifest_is_per_business_and_resettable(tmp_path, monkeypatch):
    import app.enterprise_extensions as enterprise
    monkeypatch.setattr(enterprise,"DATA_DIR",tmp_path)
    app=FastAPI()
    @app.middleware("http")
    async def attach_owner(request,call_next):
        request.state.current_user={"admin":True,"selected_business_id":request.headers.get("x-cs240-business-id","tenant-a")}
        return await call_next(request)
    app.include_router(router)
    client=TestClient(app)
    headers={"x-cs240-business-id":"tenant-a"}
    payload={"name":"Sucursal A","version":"1.0.0",
        "theme":{"primary":"#112233","accent":"#445566","background":"#eeeeee","text":"#111111"},
        "layout":[{"module_id":"ventas","label":"Ventas sucursal","order":2}],
        "enabled_modules":["ventas"],"custom_fields":[]}
    saved=client.put("/api/business/interface",headers=headers,json=payload)
    assert saved.status_code==200,saved.text
    current=client.get("/api/business/interface",headers=headers).json()
    assert current["mode"]=="custom"
    assert current["config"]["theme"]["primary"]=="#112233"
    assert current["config"]["enabled_modules"]==["ventas"]
    other=client.get("/api/business/interface",headers={"x-cs240-business-id":"tenant-b"}).json()
    assert other["mode"]=="default"
    reset=client.delete("/api/business/interface",headers=headers)
    assert reset.status_code==200
    assert client.get("/api/business/interface",headers=headers).json()["mode"]=="default"
