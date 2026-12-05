from types import SimpleNamespace
import sqlite3

from app import enterprise_extensions as extensions


def _request(business_id="business-test"):
    return SimpleNamespace(state=SimpleNamespace(current_user={
        "id": "admin-1", "username": "owner", "admin": True,
        "selected_business_id": business_id
    }))


def test_business_interface_versions_rollback_and_audit(monkeypatch, tmp_path):
    monkeypatch.setattr(extensions, "DATA_DIR", tmp_path)
    monkeypatch.delenv("CS240_HF_DATA_TOKEN", raising=False)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.delenv("CS240_DATA_REPO_ID", raising=False)
    monkeypatch.delenv("CS240_CUSTOM_UI_REPO", raising=False)
    request = _request()
    database_path = extensions._db_path(request)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    sqlite3.connect(database_path).close()

    first = extensions.UIConfig(
        name="Interfaz tienda", version="1.0.0",
        theme={"--primary": "#123456"}, enabled_modules=["ventas"],
        layout=[{"id": "ventas", "position": 1}], custom_fields=[]
    )
    published = extensions.put_interface(first, request)
    assert published["success"] is True
    assert published["version"] == "1.0.0"
    assert published["persisted"] is False

    second = extensions.UIConfig(
        name="Interfaz tienda", version="1.1.0",
        theme={"--primary": "#abcdef"}, enabled_modules=["ventas", "inventario"],
        layout=[{"id": "inventario", "position": 1}], custom_fields=[]
    )
    extensions.put_interface(second, request)

    versions = extensions.list_interface_versions(request)
    assert {item["version"] for item in versions["versions"]} == {"1.0.0", "1.1.0"}

    restored = extensions.rollback_interface_version("1.0.0", request)
    assert restored["success"] is True
    assert restored["version"] == "1.0.0"

    active = extensions.get_interface(request)
    assert active["mode"] == "custom"
    assert active["config"]["theme"]["--primary"] == "#123456"

    audit = extensions.list_business_admin_audit(request)
    actions = [item["action"] for item in audit["items"]]
    assert actions == ["interface.rollback", "interface.publish", "interface.publish"]
