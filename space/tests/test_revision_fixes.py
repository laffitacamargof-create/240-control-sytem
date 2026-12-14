"""Regression tests for the 2026-12-13 daily-review fixes."""
import sqlite3

from fastapi.testclient import TestClient

from app import main
from app.module_catalog import get_modules


def _seed(path):
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE legacy__Departamentos(IdDpto INTEGER, Departamento TEXT);
        CREATE TABLE legacy__Familias(IdFamilia INTEGER, Familia TEXT);
        CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica INTEGER, Codigo TEXT, Nombre TEXT, Familia INTEGER, IdFamilia INTEGER, PVenta REAL);
        CREATE TABLE legacy__Ventas(IdVenta INTEGER, Fecha TEXT, Inventariada TEXT, Departamento INTEGER);
        CREATE TABLE legacy__Ventas_Detalle(IdVenta INTEGER, IdCartaTecnica INTEGER, PVenta REAL, Cantidad REAL);
        CREATE TABLE legacy__Salidas(IdSalida INTEGER, Fecha TEXT, Inventariada TEXT, Departamento INTEGER);
        CREATE TABLE legacy__Salidas_Detalle(IdSalida INTEGER, Codigo INTEGER, Cantidad REAL);
        CREATE TABLE legacy__Productos(Codigo INTEGER, Nombre TEXT);
        CREATE TABLE legacy__CuentasCasa(IdCuentaCasa INTEGER, Fecha TEXT, Inventariada TEXT, Departamento INTEGER);
        CREATE TABLE legacy__CuentasCasa_Detalle(IdCuentaCasa INTEGER, IdCartaTecnica INTEGER, Cantidad REAL);
        INSERT INTO legacy__Departamentos VALUES(1,'PISO DE VENTA 1');
        INSERT INTO legacy__Familias VALUES(3,'Bebidas');
        INSERT INTO legacy__CartasTecnicas VALUES(10,'100','Cerveza',3,3,50);
        INSERT INTO legacy__Ventas VALUES(1,'2026-08-10','True',1);
        INSERT INTO legacy__Ventas VALUES(2,'2026-08-11','False',1);
        INSERT INTO legacy__Ventas_Detalle VALUES(1,10,50,4);
        INSERT INTO legacy__Ventas_Detalle VALUES(2,10,50,99);
        INSERT INTO legacy__Salidas VALUES(7,'2026-08-10','True',1);
        INSERT INTO legacy__Salidas_Detalle VALUES(7,5,2);
        INSERT INTO legacy__Productos VALUES(5,'Arroz');
        INSERT INTO legacy__CuentasCasa VALUES(9,'2026-08-10','True',1);
        INSERT INTO legacy__CuentasCasa_Detalle VALUES(9,10,1);
    """)
    con.commit(); con.close()


def _client(tmp_path, monkeypatch):
    db = tmp_path / "business.sqlite3"
    _seed(db)
    monkeypatch.setattr(main, "DB_PATH", db)
    # Keep startup from importing a mounted real data.CAB over the seed:
    # in CI the Access database is present and would replace these tables.
    monkeypatch.setattr(main, "ACCESS_DB_PATH", tmp_path / "no-data.CAB")
    main._REQUEST_DB_PATH.set(None)
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    return TestClient(main.app)


def test_catalog_is_read_only_no_delete_or_import_modules():
    ids = [item["id"] for group in get_modules() for item in group["items"]]
    assert "borrar-caja" not in ids
    assert "clasificador" not in ids
    assert "arqueo-cup" in ids


def test_session_report_page_endpoint(tmp_path, monkeypatch):
    # Date filtering is delegated to original_report (sales_period); the
    # mock honours date_from/date_to like the real backend does.
    def _fake_report(*a, **k):
        rows = [{"Fecha": "2026-08-10", "Importe": 1},
                {"Fecha": "2026-09-01", "Importe": 2}]
        return [r for r in rows
                if (not k.get("date_from") or r["Fecha"] >= k["date_from"])
                and (not k.get("date_to") or r["Fecha"] <= k["date_to"])]
    monkeypatch.setattr(main, "original_report", _fake_report)
    with _client(tmp_path, monkeypatch) as client:
        r = client.get("/api/original/reports/ventas-periodo/page",
                       params={"date_from": "2026-08-01", "date_to": "2026-08-31"})
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert r.json()["rows"][0]["Fecha"] == "2026-08-10"


def test_families_and_sales_series(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        fam = client.get("/api/original/families")
        assert fam.json() == [{"id": 3, "name": "Bebidas"}]
        series = client.get("/api/original/sales/series",
                            params={"group_by": "family", "family_ids": 3})
        assert series.status_code == 200
        rows = series.json()
        # Only the inventory-posted sale counts; family name, not just id.
        assert rows == [{"Periodo": "2026-08-10", "SerieId": 3,
                         "Serie": "Bebidas", "Cantidad": 4.0}]


def test_document_detail_endpoints(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        salida = client.get("/api/original/stock-docs/salidas/7")
        assert salida.status_code == 200
        assert salida.json()["items"][0]["ProductoNombre"] == "Arroz"
        cuenta = client.get("/api/original/recipe-docs/cuentas-casa/9")
        assert cuenta.status_code == 200
        assert cuenta.json()["items"][0]["CartaTecnicaNombre"] == "Cerveza"
        missing = client.get("/api/original/stock-docs/salidas/999")
        assert missing.status_code == 404
