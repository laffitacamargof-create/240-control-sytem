import sqlite3

from app.original_reports import sales_detail, top_sales, sales_quantity_timeseries


def _db():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE legacy__Ventas (IdVenta TEXT, Fecha TEXT, Departamento TEXT, Inventariada TEXT);
    CREATE TABLE legacy__Ventas_Detalle (IdVenta TEXT, IdCartaTecnica TEXT, Cantidad TEXT, PVenta TEXT);
    CREATE TABLE legacy__CartasTecnicas (IdCartaTecnica TEXT, Codigo TEXT, Nombre TEXT, Departamento TEXT, IdFamilia TEXT);
    CREATE TABLE legacy__Departamentos (IdDpto TEXT, Departamento TEXT);
    CREATE TABLE legacy__Familias (IdFamilia TEXT, Familia TEXT);
    INSERT INTO legacy__Departamentos VALUES ('2','Bebidas');
    INSERT INTO legacy__Familias VALUES ('7','Refrescos');
    INSERT INTO legacy__CartasTecnicas VALUES ('31','501','Jugo natural','2','7');
    INSERT INTO legacy__Ventas VALUES ('1001','2026-12-01','2','True');
    INSERT INTO legacy__Ventas_Detalle VALUES ('1001','31','3','25.50');
    INSERT INTO legacy__Ventas VALUES ('1002','2026-12-02','2','True');
    INSERT INTO legacy__Ventas_Detalle VALUES ('1002','31','2','26.00');
    """)
    return c


def test_top_sales_keeps_department_family_and_all_sales_totals():
    c = _db()
    rows = top_sales(c, limit=20)
    assert len(rows) == 1
    row = rows[0]
    assert row["Departamento"] == "Bebidas"
    assert row["Familia"] == "Refrescos"
    assert row["Codigo"] == "501"
    assert row["Nombre"] == "Jugo natural"
    assert float(row["Cantidad"]) == 5
    assert float(row["Importe"]) == 128.5
    assert row["Ventas"] == 2
    assert round(float(row["PrecioPromedio"]), 2) == 25.7
    assert float(row["PrecioMaximo"]) == 26


def test_sales_detail_keeps_department_family_code_quantity_price_and_amount():
    c = _db()
    rows = sales_detail(c, year=2026, month=12, department_id=2)
    assert len(rows) == 2
    row = rows[0]
    assert row["Departamento"] == "Bebidas"
    assert row["Familia"] == "Refrescos"
    assert row["Codigo"] == "501"
    assert row["Nombre"] == "Jugo natural"
    assert float(row["Cantidad"]) == 2
    assert float(row["Precio"]) == 26
    assert float(row["Importe"]) == 52



def test_sales_quantity_timeseries_groups_product_family_and_department_by_day():
    c = _db()
    # Add a sale on another day to prove that the result is a daily time series.
    c.execute("INSERT INTO legacy__Ventas VALUES ('1003','2027-01-03','2','True')")
    c.execute("INSERT INTO legacy__Ventas_Detalle VALUES ('1003','31','4','27.00')")

    expected = {
        "product": "501 · Jugo natural",
        "family": "Refrescos",
        "department": "Bebidas",
    }
    for group_by, label in expected.items():
        rows = sales_quantity_timeseries(
            c, group_by=group_by, date_from="2026-12-01", date_to="2027-01-31"
        )
        assert [(row["Periodo"], row["Serie"], float(row["Cantidad"])) for row in rows] == [
            ("2026-12-01", label, 3.0),
            ("2026-12-02", label, 2.0),
            ("2027-01-03", label, 4.0),
        ]


def test_sales_quantity_timeseries_rejects_unknown_grouping():
    c = _db()
    try:
        sales_quantity_timeseries(c, group_by="branch")
    except ValueError as exc:
        assert "Agrupación no válida" in str(exc)
    else:
        raise AssertionError("Expected invalid chart grouping to be rejected")
