from contextlib import contextmanager
import sqlite3

from app import main


def test_legacy_sales_register_applies_date_and_department_filters(monkeypatch):
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.executescript("""
        CREATE TABLE _legacy_import_state (id INTEGER PRIMARY KEY);
        INSERT INTO _legacy_import_state VALUES (1);
        CREATE TABLE legacy__Ventas (
            IdVenta INTEGER, Fecha TEXT, Departamento INTEGER, Importe REAL
        );
        INSERT INTO legacy__Ventas VALUES
            (1, '2026-12-01', 1, 100),
            (2, '2026-12-20', 1, 200),
            (3, '2026-12-21', 2, 300);
    """)

    @contextmanager
    def fake_db():
        yield connection

    monkeypatch.setattr(main, "db", fake_db)
    result = main.legacy_table_rows(
        "Ventas", date_from="2026-12-10", date_to="2026-12-31", department_id=1
    )
    assert result["total"] == 1
    assert [row["IdVenta"] for row in result["rows"]] == [2]
