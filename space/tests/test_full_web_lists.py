import sqlite3

from fastapi.testclient import TestClient
from app import main


def _seed_large_history(path):
    connection = sqlite3.connect(path)
    connection.executescript("""
        CREATE TABLE legacy__Departamentos(IdDpto INTEGER PRIMARY KEY, Departamento TEXT);
        CREATE TABLE legacy__Ventas(
            IdVenta INTEGER PRIMARY KEY, Fecha TEXT, Inventariada TEXT,
            Departamento INTEGER, Observaciones TEXT, TotalEfectivo REAL,
            TotalTransferencia REAL, Consignacion TEXT, Pagado REAL,
            Cliente TEXT, Entregado TEXT, Cajero TEXT
        );
        CREATE TABLE legacy__Ventas_Detalle(IdVenta INTEGER, PVenta REAL, Cantidad REAL);
        CREATE TABLE legacy__Ventas_Extracciones(IdVenta INTEGER, Cantidad REAL);
        CREATE TABLE legacy__POS(
            IdVenta INTEGER PRIMARY KEY, Fecha TEXT, Importe REAL,
            TotalEfectivo REAL, TotalTransferencia REAL,
            EfectivoDevuelto REAL, TransferenciaDevuelta REAL
        );
        CREATE TABLE legacy__POS_Detalle(IdVenta INTEGER, PVenta REAL, Cantidad REAL);
        CREATE TABLE legacy__POS_Devolucion(IdVenta INTEGER, TotalEfectivo REAL, TotalTransferencia REAL);
        INSERT INTO legacy__Departamentos VALUES(1, 'Principal');
    """)
    connection.executemany(
        "INSERT INTO legacy__Ventas VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        [(i, "2026-01-01", "True", 1, "", 0, 0, "False", 0, "", "", "test")
         for i in range(1, 1206)]
    )
    connection.executemany(
        "INSERT INTO legacy__POS VALUES(?,?,?,?,?,?,?)",
        [(i, "2026-01-01", 0, 0, 0, 0, 0) for i in range(1, 1106)]
    )
    connection.commit()
    connection.close()


def test_original_sales_and_pos_lists_are_not_truncated_at_old_limits(monkeypatch, tmp_path):
    database = tmp_path / "business.sqlite3"
    _seed_large_history(database)
    monkeypatch.setattr(main, "DB_PATH", database)
    main._REQUEST_DB_PATH.set(None)
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")

    with TestClient(main.app) as client:
        sales = client.get("/api/original/sales?limit=100000")
        assert sales.status_code == 200, sales.text
        assert len(sales.json()) == 1205
        assert sales.json()[-1]["IdVenta"] == 1

        pos = client.get("/api/original/pos?limit=100000")
        assert pos.status_code == 200, pos.text
        assert len(pos.json()) == 1105
        assert pos.json()[-1]["IdVenta"] == 1

    main._REQUEST_DB_PATH.set(None)
