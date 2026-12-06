import sqlite3

from app.original_reports import sales_period, sales_period_summary


def _sales_db():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.executescript("""
        CREATE TABLE legacy__Ventas (
            IdVenta INTEGER, Fecha TEXT, Departamento INTEGER, Inventariada TEXT
        );
        CREATE TABLE legacy__Ventas_Detalle (
            IdVenta INTEGER, IdCartaTecnica INTEGER, PVenta REAL, Cantidad REAL
        );
        CREATE TABLE legacy__CartasTecnicas (
            IdCartaTecnica INTEGER, Codigo TEXT, Nombre TEXT
        );
        CREATE TABLE legacy__Ventas_Detalle_Codigos (
            IdVenta INTEGER, IdCartaTecnica INTEGER, Codigo INTEGER, Cantidad REAL
        );
        CREATE TABLE legacy__Productos (Codigo INTEGER, PCosto REAL);
        CREATE TABLE legacy__Ventas_Extracciones (IdVenta INTEGER, Cantidad REAL);
        CREATE TABLE legacy__Departamentos (IdDpto INTEGER, Departamento TEXT);
        CREATE TABLE legacy__OtrosGastos (Fecha TEXT, Monto REAL);
        INSERT INTO legacy__Departamentos VALUES (1, 'Salón');
        INSERT INTO legacy__Ventas VALUES (1, '2026-12-05', 1, 'True');
        INSERT INTO legacy__CartasTecnicas VALUES (5, '500', 'Plato');
        INSERT INTO legacy__Ventas_Detalle VALUES (1, 5, 100, 2);
        INSERT INTO legacy__Ventas_Detalle_Codigos VALUES
            (1, 5, 1001, 3), (1, 5, 1002, 1);
        INSERT INTO legacy__Productos VALUES (1001, 10), (1002, 5);
        INSERT INTO legacy__Ventas_Extracciones VALUES (1, 10);
        INSERT INTO legacy__OtrosGastos VALUES ('2026-12-05', 20);
    """)
    return connection


def test_sales_period_restores_cost_margin_and_profit_inputs():
    connection = _sales_db()
    rows = sales_period(connection)
    assert len(rows) == 1
    row = rows[0]
    assert row["ImporteVenta"] == 200
    assert row["ImporteCoste"] == 70
    assert row["Extracciones"] == 10
    assert row["TOTAL"] == 190
    assert row["GananciaAntesDeGastos"] == 120
    assert row["MargenComercial"] == 0.35
    assert row["CostoDisponible"] is True


def test_sales_period_summary_matches_legacy_profit_formula():
    connection = _sales_db()
    rows = sales_period(connection)
    summary = sales_period_summary(connection, rows, "2026-12-01", "2026-12-31")
    assert summary["ImporteCoste"] == 70
    assert summary["ImporteVenta"] == 200
    assert summary["OtrosGastos"] == 20
    assert summary["Extracciones"] == 10
    assert summary["Ganancia"] == 100
    assert summary["MargenComercial"] == 0.35
    assert summary["cost_available"] is True
    assert summary["expenses_available"] is True

def test_sales_period_applies_exact_date_bounds_before_month_grouping():
    connection = _sales_db()
    connection.executescript("""
        INSERT INTO legacy__Ventas VALUES (2, '2026-12-25', 1, 'True');
        INSERT INTO legacy__Ventas_Detalle VALUES (2, 5, 100, 1);
        INSERT INTO legacy__Ventas_Detalle_Codigos VALUES (2, 5, 1001, 3), (2, 5, 1002, 1);
        INSERT INTO legacy__Ventas_Extracciones VALUES (2, 5);
        INSERT INTO legacy__OtrosGastos VALUES ('2026-12-25', 40);
    """)
    rows = sales_period(connection, date_from="2026-12-20", date_to="2026-12-31")
    assert len(rows) == 1
    assert rows[0]["Documentos"] == 1
    assert rows[0]["ImporteVenta"] == 100
    assert rows[0]["Extracciones"] == 5
