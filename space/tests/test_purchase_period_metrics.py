import sqlite3

from app.original_reports import purchases_period


def test_purchase_period_includes_weighted_average_cost_and_quantity():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.executescript("""
        CREATE TABLE legacy__Recepciones (
            IdRecepcion INTEGER, Fecha TEXT, Departamento INTEGER, Inventariada TEXT
        );
        CREATE TABLE legacy__Recepciones_Detalle (
            IdRecepcion INTEGER, Codigo INTEGER, PCosto REAL, Cantidad REAL
        );
        CREATE TABLE legacy__Departamentos (IdDpto INTEGER, Departamento TEXT);
        INSERT INTO legacy__Departamentos VALUES (1, 'Almacén');
        INSERT INTO legacy__Recepciones VALUES
            (10, '2026-12-01', 1, 'True'),
            (11, '2026-12-02', 1, 'True');
        INSERT INTO legacy__Recepciones_Detalle VALUES
            (10, 100, 10, 2),
            (11, 101, 20, 3);
    """)
    rows = purchases_period(connection)
    assert len(rows) == 1
    row = rows[0]
    assert row["ImporteCoste"] == 80
    assert row["Importe"] == 80
    assert row["SumaDeCantidad"] == 5
    assert row["Unidades"] == 5
    assert row["PromedioDePCosto"] == 16
    assert row["Documentos"] == 2

def test_purchase_period_applies_exact_date_bounds():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.executescript("""
        CREATE TABLE legacy__Recepciones (
            IdRecepcion INTEGER, Fecha TEXT, Departamento INTEGER, Inventariada TEXT
        );
        CREATE TABLE legacy__Recepciones_Detalle (
            IdRecepcion INTEGER, Codigo INTEGER, PCosto REAL, Cantidad REAL
        );
        CREATE TABLE legacy__Departamentos (IdDpto INTEGER, Departamento TEXT);
        INSERT INTO legacy__Departamentos VALUES (1, 'Almacén');
        INSERT INTO legacy__Recepciones VALUES
            (10, '2026-12-01', 1, 'True'), (11, '2026-12-20', 1, 'True');
        INSERT INTO legacy__Recepciones_Detalle VALUES
            (10, 100, 10, 2), (11, 100, 20, 3);
    """)
    rows = purchases_period(connection, date_from="2026-12-10", date_to="2026-12-31")
    assert len(rows) == 1
    assert rows[0]["Documentos"] == 1
    assert rows[0]["ImporteCoste"] == 60
    assert rows[0]["SumaDeCantidad"] == 3
