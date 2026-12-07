import os
import sqlite3

import pytest
from fastapi.testclient import TestClient
from app import main


def test_real_data_cab_bootstrap_and_read_only_original_views(monkeypatch):
    if not main.ACCESS_DB_PATH.is_file():
        pytest.skip("data.CAB is not mounted in this test environment")
    with TestClient(main.app) as client:
        status = client.get("/api/legacy/status")
        assert status.status_code == 200
        info = status.json()
        assert info.get("imported") or info.get("already_current"), info
        tables = client.get("/api/legacy/tables").json()
        table_names = {t["name"] for t in tables}
        assert {"Productos", "Familias", "Departamentos", "Ventas", "Ventas_Detalle", "Recepciones"} <= table_names
        assert "Usuarios" not in table_names
        products = client.get("/api/original/products").json()
        assert len(products) == 187
        assert sum(1 for p in products if p["active"]) > 0
        stock = client.get("/api/original/stock").json()
        assert len(stock) == 374
        assert len(client.get("/api/original/departments").json()) == 2
        assert len(client.get("/api/original/families").json()) > 0
        daily_chart = client.get("/api/original/sales/series?group_by=department&limit=100000")
        assert daily_chart.status_code == 200, daily_chart.text
        chart_rows = daily_chart.json()
        assert chart_rows and all(len(str(row["Periodo"])) == 10 for row in chart_rows)
        departments = client.get("/api/original/departments").json()
        selected = [int(row["id"]) for row in departments]
        query = "&".join("department_ids=" + str(value) for value in selected)
        multi_chart = client.get("/api/original/sales/series?group_by=department&" + query)
        assert multi_chart.status_code == 200, multi_chart.text
        assert multi_chart.json()
        assert {str(row["SerieId"]) for row in multi_chart.json()} <= {str(value) for value in selected}
        assert client.get("/api/original/reports/ventas-pdf?group_by=all").status_code == 404
        dash = client.get("/api/dashboard").json()
        assert dash["source"] == "data.CAB"
        assert dash["products"] > 0 and dash["sales_count"] == 14
        assert client.get("/api/legacy/tables/Usuarios").status_code == 403

        # The general read API must expose every row across multiple pages.
        first = client.get("/api/v1/tables/Productos?offset=0&limit=100")
        second = client.get("/api/v1/tables/Productos?offset=100&limit=100")
        assert first.status_code == second.status_code == 200
        page1, page2 = first.json(), second.json()
        assert page1["total"] == 187
        assert len(page1["rows"]) == 100
        assert len(page2["rows"]) == 87
        assert page1["has_more"] is True
        assert page2["has_more"] is False

        # Web and Android are strictly read-only for the original business data.
        assert client.post("/api/original/receipts", json={}).status_code == 422
        assert client.post("/api/original/sales", json={}).status_code == 422

        # Legacy Access credentials are intentionally excluded from tenant snapshots.
        # Web authentication is handled by the Supabase account/session layer.


def test_startup_automatically_imports_cab_into_demo_business_database():
    if not main.ACCESS_DB_PATH.is_file():
        pytest.skip("data.CAB is not mounted in this test environment")
    demo_id = os.getenv(
        "CS240_DEMO_BUSINESS_ID", "35f740e3-5d3e-49db-b26e-0fa7ca84b8c0"
    )
    business_db = main.DATA_DIR / "businesses" / demo_id / "controlsystem240.sqlite3"
    with TestClient(main.app):
        assert business_db.is_file(), "El arranque no creó la base del negocio de demostración."
        with sqlite3.connect(business_db) as connection:
            tables = {
                row[0] for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            assert "legacy__Productos" in tables
            assert connection.execute(
                "SELECT COUNT(*) FROM legacy__Productos"
            ).fetchone()[0] == 187
        with sqlite3.connect(main.DB_PATH) as connection:
            platform_tables = {
                row[0] for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            assert "legacy__Productos" not in platform_tables
