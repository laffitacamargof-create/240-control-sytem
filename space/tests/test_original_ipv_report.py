import sqlite3

from app.original_reports import ipv_report


def test_ipv_restores_legacy_columns_and_only_active_technical_cards():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.executescript("""
        CREATE TABLE legacy__Familias (IdFamilia TEXT, Familia TEXT);
        CREATE TABLE legacy__CartasTecnicas (
            IdCartaTecnica TEXT, Familia TEXT, Codigo TEXT, Nombre TEXT,
            Activa TEXT, PVenta TEXT
        );
        INSERT INTO legacy__Familias VALUES ('2', 'Bebidas'), ('10', 'Comidas');
        INSERT INTO legacy__CartasTecnicas VALUES
            ('1', '2', '200', 'Jugo', 'True', '125.50'),
            ('2', '10', '100', 'Plato', '-1', '250'),
            ('3', '2', '300', 'Inactivo', 'False', '90');
    """)
    rows = ipv_report(connection)
    assert [row["Codigo"] for row in rows] == ["100", "200"]
    assert rows[0] == {
        "Familia": "10 - Comidas", "Codigo": "100", "Nombre": "Plato",
        "Inicio": "", "Entrada": "", "Salida": "", "Total": "", "Final": "",
        "Venta": "", "Precio": "250", "Importe": ""
    }
    assert list(rows[1]) == [
        "Familia", "Codigo", "Nombre", "Inicio", "Entrada", "Salida",
        "Total", "Final", "Venta", "Precio", "Importe"
    ]


def test_ipv_returns_empty_when_legacy_catalogs_are_missing():
    connection = sqlite3.connect(":memory:")
    assert ipv_report(connection) == []
