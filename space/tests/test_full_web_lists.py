import sqlite3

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
        CREATE TABLE legacy__Ventas_Detalle(IdVenta INTEGER, IdCartaTecnica INTEGER, PVenta REAL, Cantidad REAL);
        CREATE TABLE legacy__Ventas_Extracciones(IdVenta INTEGER, Cantidad REAL);
        CREATE TABLE legacy__POS(
            IdVenta INTEGER PRIMARY KEY, Fecha TEXT, Importe REAL,
            TotalEfectivo REAL, TotalTransferencia REAL,
            EfectivoDevuelto REAL, TransferenciaDevuelta REAL
        );
        CREATE TABLE legacy__POS_Detalle(IdVenta INTEGER, PVenta REAL, Cantidad REAL);
        CREATE TABLE legacy__POS_Devolucion(IdVenta INTEGER, TotalEfectivo REAL, TotalTransferencia REAL);
        CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica INTEGER, Codigo TEXT, Nombre TEXT);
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
    connection.executemany(
        "INSERT INTO legacy__CartasTecnicas VALUES(?,?,?)",
        [(i, str(i), "Producto " + str(i)) for i in range(1, 151)]
    )
    connection.executemany(
        "INSERT INTO legacy__Ventas_Detalle VALUES(?,?,?,?)",
        [(i, i, 1, 1) for i in range(1, 151)]
    )
    connection.commit()
    connection.close()


def test_original_sales_and_pos_lists_are_not_truncated_at_old_limits(monkeypatch, tmp_path):
    database = tmp_path / "business.sqlite3"
    _seed_large_history(database)
    monkeypatch.setattr(main, "DB_PATH", database)
    main._REQUEST_DB_PATH.set(None)
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")

    sales = main.original_sales(limit=100000)
    assert len(sales) == 1205
    assert sales[-1]["IdVenta"] == 1

    pos = main.original_pos_sales(limit=100000)
    assert len(pos) == 1105
    assert pos[-1]["IdVenta"] == 1

    connection = sqlite3.connect(database)
    connection.row_factory = sqlite3.Row
    top = main.top_sales(connection, limit=200)
    connection.close()
    assert len(top) == 150

    main._REQUEST_DB_PATH.set(None)


def test_demo_report_pagination_keeps_full_total_on_first_and_later_pages(monkeypatch, tmp_path):
    database = tmp_path / "business.sqlite3"
    _seed_large_history(database)
    monkeypatch.setattr(main, "DB_PATH", database)
    main._REQUEST_DB_PATH.set(None)

    # Top ventas is a ranking capped at 20 (Build 26 review); pagination
    # totals must still reflect the capped list across pages.
    first = main._original_report_page("top-ventas", offset=0, limit=10)
    second = main._original_report_page("top-ventas", offset=10, limit=10)

    assert first["total"] == 20
    assert len(first["rows"]) == 10
    assert first["has_more"] is True
    assert second["total"] == 20
    assert len(second["rows"]) == 10
    assert second["has_more"] is False
