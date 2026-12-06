import sqlite3

from fastapi.testclient import TestClient

import app.main as main
from app.original_logic import list_original_products
from app.original_operations import list_recipes


def test_product_and_recipe_views_keep_every_original_column():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.executescript("""
        CREATE TABLE legacy__Productos (
            Codigo TEXT, Nombre TEXT, UM TEXT, PCosto TEXT, StockMin TEXT,
            Activo TEXT, IdFamilia TEXT, CampoExtraOriginal TEXT
        );
        CREATE TABLE legacy__Familias (IdFamilia TEXT, Familia TEXT);
        CREATE TABLE legacy__UM (IdUM TEXT, UM TEXT);
        INSERT INTO legacy__Productos VALUES
            ('1','Producto','1','2.5','3','True','1','valor-original');
        INSERT INTO legacy__Familias VALUES ('1','Familia');
        INSERT INTO legacy__UM VALUES ('1','unidad');

        CREATE TABLE legacy__CartasTecnicas (
            IdCartaTecnica TEXT, Codigo TEXT, Departamento TEXT, Familia TEXT,
            Nombre TEXT, PVenta TEXT, SalarioUnidad TEXT, SalarioPorciento TEXT,
            Cocina TEXT, Activa TEXT, CampoExtraOriginal TEXT
        );
        CREATE TABLE legacy__Departamentos (IdDpto TEXT, Departamento TEXT);
        INSERT INTO legacy__Departamentos VALUES ('1','Principal');
        INSERT INTO legacy__CartasTecnicas VALUES
            ('1','C1','1','1','Carta','10','0','0','False','True','valor-carta');
    """)

    products = list_original_products(connection)
    recipes = list_recipes(connection)

    assert products[0]["CampoExtraOriginal"] == "valor-original"
    assert recipes[0]["CampoExtraOriginal"] == "valor-carta"
    connection.close()


def test_legacy_table_api_returns_every_column_and_every_page(tmp_path, monkeypatch):
    main._REQUEST_DB_PATH.set(None)
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "all-columns.sqlite3")
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    main.init_db()
    with main.db() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS _legacy_import_state (
                id INTEGER PRIMARY KEY, sha256 TEXT, source_name TEXT,
                imported_at TEXT, table_count INTEGER
            )
        """)
        connection.execute("""
            CREATE TABLE legacy__Productos (
                Codigo TEXT, Nombre TEXT, CampoExtraOriginal TEXT
            )
        """)
        connection.executemany(
            "INSERT INTO legacy__Productos VALUES (?,?,?)",
            [(str(i), f"Producto {i}", f"extra-{i}") for i in range(300)]
        )

    with TestClient(main.app) as client:
        first = client.get("/api/legacy/tables/Productos?offset=0&limit=250")
        second = client.get("/api/legacy/tables/Productos?offset=250&limit=250")

    assert first.status_code == second.status_code == 200
    page1, page2 = first.json(), second.json()
    assert page1["columns"] == ["Codigo", "Nombre", "CampoExtraOriginal"]
    assert page1["total"] == page2["total"] == 300
    assert len(page1["rows"]) == 250
    assert len(page2["rows"]) == 50
    assert page1["rows"][0]["CampoExtraOriginal"] == "extra-0"
    assert page2["rows"][-1]["CampoExtraOriginal"] == "extra-299"
