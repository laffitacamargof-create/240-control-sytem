import sqlite3
import pytest
from app.original_operations import save_cash_count
from app.original_reports import cash_count_totals


def _connection():
    connection = sqlite3.connect(":memory:")
    connection.execute("""
        CREATE TABLE legacy__Ventas_BilletesMonedas (
            IdVenta TEXT, B5000CUP TEXT, B2000CUP TEXT, B1000CUP TEXT,
            B500CUP TEXT, B200CUP TEXT, B100CUP TEXT, B50CUP TEXT,
            B20CUP TEXT, B10CUP TEXT, B5CUP TEXT, B3CUP TEXT,
            B1CUP TEXT, USDCantidad TEXT, TC TEXT
        )
    """)
    return connection


def test_cash_count_is_saved_and_replaced_by_original_id():
    connection = _connection()
    values = {"B5000CUP": 1, "B2000CUP": 2, "B1000CUP": 0,
              "B500CUP": 1, "B200CUP": 0, "B100CUP": 0,
              "B50CUP": 0, "B20CUP": 0, "B10CUP": 0,
              "B5CUP": 0, "B3CUP": 0, "B1CUP": 0,
              "USDCantidad": 10, "TC": 300}
    save_cash_count(connection, 0, values)
    first = connection.execute(
        "SELECT B5000CUP,B2000CUP,USDCantidad,TC FROM legacy__Ventas_BilletesMonedas WHERE IdVenta='0'"
    ).fetchone()
    assert first == ("1", "2", "10.0", "300.0")
    values["B5000CUP"] = 3
    save_cash_count(connection, 0, values)
    assert connection.execute(
        "SELECT COUNT(*) FROM legacy__Ventas_BilletesMonedas WHERE IdVenta='0'"
    ).fetchone()[0] == 1
    assert connection.execute(
        "SELECT B5000CUP FROM legacy__Ventas_BilletesMonedas WHERE IdVenta='0'"
    ).fetchone()[0] == "3"


def test_cash_count_rejects_negative_denominations():
    connection = _connection()
    with pytest.raises(ValueError):
        save_cash_count(connection, 0, {"B5000CUP": -1})


def test_cash_count_formula_matches_original_cup_and_usd_calculation():
    result = cash_count_totals(
        {"B5000CUP": 1, "B2000CUP": 2, "B1000CUP": 0, "B500CUP": 1,
         "B200CUP": 0, "B100CUP": 0, "B50CUP": 0, "B20CUP": 0,
         "B10CUP": 0, "B5CUP": 0, "B3CUP": 0, "B1CUP": 0,
         "USDCantidad": 10, "TC": 300},
        15000
    )
    assert result["cup_total"] == 9500
    assert result["usd_converted"] == 3000
    assert result["counted_total"] == 12500
    assert result["difference"] == 2500
