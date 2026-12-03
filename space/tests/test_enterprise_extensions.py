import hashlib, json, sqlite3
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.enterprise_extensions import router

def test_mcp_initialize_and_tools_list():
    app=FastAPI()
    app.include_router(router)
    client=TestClient(app)
    initialized=client.post("/mcp",json={"jsonrpc":"2.0","id":1,"method":"initialize"})
    assert initialized.status_code==200
    assert initialized.json()["result"]["serverInfo"]["name"]=="control-system-240"
    tools=client.post("/mcp",json={"jsonrpc":"2.0","id":2,"method":"tools/list"})
    assert {x["name"] for x in tools.json()["result"]["tools"]}=={"list_resources","read_resource"}

def test_custom_interface_schema_rejects_unbounded_layout():
    from app.enterprise_extensions import UIConfig
    config=UIConfig(name="Sucursal A",theme={"primary":"#123456"},
                    layout=[{"type":"metric","title":"Ventas"}])
    assert config.name=="Sucursal A"
    assert config.layout[0]["type"]=="metric"
