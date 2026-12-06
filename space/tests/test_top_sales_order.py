from app.original_reports import top_sales


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
    def fetchone(self):
        return self.rows[0] if self.rows else None
    def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self):
        self.calls = []
    def execute(self, sql, params=()):
        self.calls.append((sql, params))
        if "sqlite_master" in sql:
            return FakeCursor([{"present": 1}])
        return FakeCursor([
            {"Codigo": 10, "Nombre": "Más vendido", "Cantidad": 30, "Importe": 300, "Ventas": 5},
            {"Codigo": 11, "Nombre": "Menos vendido", "Cantidad": 2, "Importe": 500, "Ventas": 1},
        ])


def test_top_sales_query_orders_by_quantity_then_amount_and_applies_date_range():
    connection = FakeConnection()
    top_sales(connection, 100, "2026-01-01", "2026-12-31")
    sql, params = connection.calls[-1]
    assert "ORDER BY Cantidad DESC,Importe DESC" in sql
    assert params[:4] == ("2026-01-01", "2026-01-01", "2026-12-31", "2026-12-31")
