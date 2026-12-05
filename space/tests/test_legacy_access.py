import sqlite3
from types import SimpleNamespace
from app import legacy_access

def test_access_import_preserves_table_and_rows(tmp_path, monkeypatch):
    source = tmp_path / "data.CAB"
    source.write_bytes(b"fixture")
    monkeypatch.setattr(legacy_access.shutil, "which", lambda name: "/usr/bin/" + name)

    def fake_run(args, **kwargs):
        if args[0] == "mdb-tables":
            return SimpleNamespace(stdout="Productos\nFamilias\n")
        if args[0] == "mdb-export" and args[-1] == "Productos":
            return SimpleNamespace(stdout='Codigo,Nombre,Precio\nA1,Cafe,2.50\nB2,Azucar,1.25\n')
        if args[0] == "mdb-export" and args[-1] == "Familias":
            return SimpleNamespace(stdout='Id,Nombre\n1,Bebidas\n')
        raise AssertionError(args)

    monkeypatch.setattr(legacy_access.subprocess, "run", fake_run)
    connection = sqlite3.connect(":memory:")
    result = legacy_access.import_access(source, connection)

    assert result["imported"] is True
    assert result["table_count"] == 2
    assert connection.execute('SELECT COUNT(*) FROM "legacy__Productos"').fetchone()[0] == 2
    assert connection.execute('SELECT "Nombre" FROM "legacy__Productos" WHERE "Codigo"=?', ("A1",)).fetchone()[0] == "Cafe"
    tables = legacy_access.read_legacy_tables(connection)
    assert {t["name"] for t in tables} == {"Productos", "Familias"}

def test_import_skips_same_database_hash(tmp_path, monkeypatch):
    source = tmp_path / "data.CAB"
    source.write_bytes(b"same")
    monkeypatch.setattr(legacy_access.shutil, "which", lambda name: "/usr/bin/" + name)
    calls = []
    def fake_run(args, **kwargs):
        calls.append(args[0])
        return SimpleNamespace(stdout="Productos\n" if args[0] == "mdb-tables" else 'Id\n1\n')
    monkeypatch.setattr(legacy_access.subprocess, "run", fake_run)
    connection = sqlite3.connect(":memory:")
    first = legacy_access.import_access(source, connection)
    second = legacy_access.import_access(source, connection)
    assert first["imported"] is True
    assert second["already_current"] is True
    assert calls.count("mdb-export") == 1
