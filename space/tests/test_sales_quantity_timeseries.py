import sqlite3

from app.original_reports import sales_quantity_timeseries


def make_sales_db():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.executescript("""
      CREATE TABLE legacy__Ventas(
        IdVenta INTEGER, Fecha TEXT, Departamento INTEGER, Inventariada TEXT
      );
      CREATE TABLE legacy__Ventas_Detalle(
        IdVenta INTEGER, IdCartaTecnica INTEGER, Cantidad REAL, PVenta REAL
      );
      CREATE TABLE legacy__CartasTecnicas(
        IdCartaTecnica INTEGER, Codigo INTEGER, Nombre TEXT,
        Departamento INTEGER, IdFamilia INTEGER
      );
      CREATE TABLE legacy__Departamentos(IdDpto INTEGER, Departamento TEXT);
      CREATE TABLE legacy__Familias(IdFamilia INTEGER, Familia TEXT);
      INSERT INTO legacy__Ventas VALUES
        (1, '2026-01-05', 1, 'True'),
        (2, '2026-02-05', 2, 'True'),
        (3, '2026-02-10', 1, 'False'),
        (4, '2026-02-11', 1, 'True');
      INSERT INTO legacy__CartasTecnicas VALUES
        (10, 1001, 'Cafe', 1, 5),
        (11, 1002, 'Pan', 2, 5),
        (12, 1003, 'Leche', 1, 6);
      INSERT INTO legacy__Departamentos VALUES (1, 'Bebidas'), (2, 'Panaderia');
      INSERT INTO legacy__Familias VALUES (5, 'Alimentos'), (6, 'Lacteos');
      INSERT INTO legacy__Ventas_Detalle VALUES
        (1, 10, 3, 10),
        (2, 10, 2, 10),
        (2, 11, 4, 5),
        (3, 12, 50, 2),
        (4, 12, 50, 2);
    """)
    return connection


def test_sales_quantity_series_by_product_and_day():
    connection = make_sales_db()
    rows = sales_quantity_timeseries(connection, group_by="product")
    values = {(row["Periodo"], row["Serie"]): row["Cantidad"] for row in rows}
    assert values[("2026-01-05", "1001 · Cafe")] == 3
    assert values[("2026-02-05", "1001 · Cafe")] == 2
    assert values[("2026-02-05", "1002 · Pan")] == 4
    assert values[("2026-02-11", "1003 · Leche")] == 50


def test_sales_quantity_series_by_family_and_department():
    connection = make_sales_db()
    family_rows = sales_quantity_timeseries(connection, group_by="family")
    family_values = {(row["Periodo"], row["Serie"]): row["Cantidad"] for row in family_rows}
    assert family_values[("2026-01-05", "Alimentos")] == 3
    assert family_values[("2026-02-05", "Alimentos")] == 6

    department_rows = sales_quantity_timeseries(connection, group_by="department")
    department_values = {(row["Periodo"], row["Serie"]): row["Cantidad"] for row in department_rows}
    assert department_values[("2026-01-05", "Bebidas")] == 3
    assert department_values[("2026-02-05", "Bebidas")] == 2
    assert department_values[("2026-02-05", "Panaderia")] == 4


def test_sales_quantity_series_respects_date_filter():
    connection = make_sales_db()
    rows = sales_quantity_timeseries(
        connection, group_by="product", date_from="2026-02-01", date_to="2026-02-28"
    )
    assert {row["Periodo"] for row in rows} == {"2026-02-05", "2026-02-11"}



def test_sales_quantity_series_can_filter_a_specific_family():
    connection = make_sales_db()
    rows = sales_quantity_timeseries(connection, group_by="product", family_id=6)
    assert rows
    assert {row["Serie"] for row in rows} == {"1003 · Leche"}
    assert sum(row["Cantidad"] for row in rows) == 50


def test_sales_quantity_series_returns_more_than_eight_series_when_requested():
    connection = make_sales_db()
    rows = sales_quantity_timeseries(connection, group_by="product", limit=5000)
    assert len({row["SerieId"] for row in rows}) == 3



def test_sales_quantity_series_includes_all_selected_products_beyond_eight():
    connection = make_sales_db()
    for index in range(10):
        card_id = 200 + index
        sale_id = 300 + index
        connection.execute(
            "INSERT INTO legacy__CartasTecnicas VALUES (?, ?, ?, ?, ?)",
            (card_id, 2000 + index, f"Producto {index}", 1, 7),
        )
        connection.execute(
            "INSERT INTO legacy__Ventas VALUES (?, ?, ?, ?)",
            (sale_id, "2026-03-01", 1, "True"),
        )
        connection.execute(
            "INSERT INTO legacy__Ventas_Detalle VALUES (?, ?, ?, ?)",
            (sale_id, card_id, index + 1, 1),
        )
    connection.commit()

    rows = sales_quantity_timeseries(connection, group_by="product", limit=100000)
    product_ids = {row["SerieId"] for row in rows}
    assert len(product_ids) == 13
    assert all(str(200 + index) in product_ids for index in range(10))



def test_sales_quantity_series_normalizes_access_date_and_applies_iso_filters():
    connection = make_sales_db()
    connection.execute(
        "INSERT INTO legacy__Ventas VALUES (?, ?, ?, ?)",
        (99, "08/11/26 0", 1, "True"),
    )
    connection.execute(
        "INSERT INTO legacy__Ventas_Detalle VALUES (?, ?, ?, ?)",
        (99, 10, 7, 1),
    )
    connection.commit()

    all_rows = sales_quantity_timeseries(connection, group_by="product")
    assert ("2026-11-08", "1001 · Cafe", 7) in {
        (row["Periodo"], row["Serie"], row["Cantidad"]) for row in all_rows
    }

    filtered = sales_quantity_timeseries(
        connection, group_by="product", date_from="2026-11-08", date_to="2026-11-08"
    )
    assert filtered
    assert {row["Periodo"] for row in filtered} == {"2026-11-08"}



def test_sales_quantity_series_filters_multiple_departments_families_and_products():
    connection = make_sales_db()

    departments = sales_quantity_timeseries(
        connection, group_by="department", department_ids=[1, 2]
    )
    assert {row["SerieId"] for row in departments} == {"1", "2"}

    families = sales_quantity_timeseries(
        connection, group_by="family", family_ids=["5", "6"]
    )
    assert {row["SerieId"] for row in families} == {"5", "6"}

    products = sales_quantity_timeseries(
        connection, group_by="product", codes=[1001, 1002]
    )
    assert {row["Serie"] for row in products} == {"1001 · Cafe", "1002 · Pan"}
