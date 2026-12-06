import sqlite3
import unittest

from space.app.original_cash import save_cash_count


class OriginalCashCountTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("""CREATE TABLE Ventas_BilletesMonedas (
            IdVenta INTEGER PRIMARY KEY, B5000CUP INTEGER DEFAULT 0,
            B2000CUP INTEGER DEFAULT 0, B1000CUP INTEGER DEFAULT 0,
            B500CUP INTEGER DEFAULT 0, B200CUP INTEGER DEFAULT 0,
            B100CUP INTEGER DEFAULT 0, B50CUP INTEGER DEFAULT 0,
            B20CUP INTEGER DEFAULT 0, B10CUP INTEGER DEFAULT 0,
            B5CUP INTEGER DEFAULT 0, B3CUP INTEGER DEFAULT 0,
            B1CUP INTEGER DEFAULT 0, USDCantidad REAL DEFAULT 0, TC REAL DEFAULT 0
        )""")

    def tearDown(self):
        self.connection.close()

    def test_saves_and_updates_original_single_arqueo_record(self):
        denominations = {"B5000CUP": 1, "B200CUP": 2, "B1CUP": 3}
        first = save_cash_count(self.connection, denominations, 10, 250)
        self.assertEqual(first["cup_total"], 5403)
        self.assertEqual(first["usd_equivalent"], 2500)
        second = save_cash_count(self.connection, {"B5000CUP": 2}, 4, 300)
        self.assertEqual(second["cup_total"], 10000)
        rows = self.connection.execute("SELECT * FROM Ventas_BilletesMonedas").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["IdVenta"], 0)
        self.assertEqual(rows[0]["B5000CUP"], 2)
        self.assertEqual(rows[0]["B200CUP"], 0)
        self.assertEqual(rows[0]["USDCantidad"], 4)
        self.assertEqual(rows[0]["TC"], 300)

    def test_rejects_negative_or_fractional_denomination_counts(self):
        for value in (-1, 1.5):
            with self.assertRaises(ValueError):
                save_cash_count(self.connection, {"B100CUP": value}, 0, 0)
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM Ventas_BilletesMonedas").fetchone()[0], 0)

    def test_rejects_non_finite_usd_quantity_and_exchange_rate(self):
        for usd, rate in ((float("nan"), 250), (float("inf"), 250), (10, float("nan")), (10, float("inf"))):
            with self.subTest(usd=usd, rate=rate):
                with self.assertRaisesRegex(ValueError, "finitos"):
                    save_cash_count(self.connection, {"B100CUP": 1}, usd, rate)
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM Ventas_BilletesMonedas").fetchone()[0], 0)

    def test_refuses_schema_without_original_record_key(self):
        self.connection.execute("DROP TABLE Ventas_BilletesMonedas")
        self.connection.execute("CREATE TABLE CashCount (B100CUP INTEGER, USDCantidad REAL, TC REAL)")
        with self.assertRaisesRegex(ValueError, "clave"):
            save_cash_count(self.connection, {"B100CUP": 1}, 0, 0)


if __name__ == "__main__":
    unittest.main()
