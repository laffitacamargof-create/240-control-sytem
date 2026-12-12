import hashlib
import os
import sqlite3
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from app import main


def test_real_data_cab_bootstrap_and_read_only_original_views(monkeypatch, tmp_path):
    if not main.ACCESS_DB_PATH.is_file():
        pytest.skip("data.CAB is not mounted in this test environment")

    business_id = str(uuid.uuid4())
    web_token = "cab-integration-owner-session"
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")
    monkeypatch.setenv("CS240_HF_DATA_TOKEN", "")
    monkeypatch.setenv("CS240_DATA_REPO_ID", "")
    monkeypatch.setattr(main, "DATA_DIR", tmp_path / "platform-data")
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "platform.sqlite3")
    monkeypatch.setattr(main, "_RESTORED_BUSINESSES", set())
    monkeypatch.setattr(main, "_BUSINESS_DATA_SOURCES", {})
    monkeypatch.setattr(
        main, "_download_business_cab",
        lambda requested_business: Path(main.ACCESS_DB_PATH)
        if requested_business == business_id else None
    )
    main._REQUEST_DB_PATH.set(None)
    main.init_db()
    with main.db() as connection:
        connection.execute(
            """INSERT INTO web_sessions(
                token_hash,user_id,username,admin,expires_at,supabase_token,selected_business_id
            ) VALUES(?,?,?,?,?,?,?)""",
            (
                hashlib.sha256(web_token.encode()).hexdigest(), "cab-owner", "cab_owner",
                1, "2999-01-01T00:00:00+00:00", "cab-supabase-session", business_id
            )
        )

    monkeypatch.setattr(main, "supabase_rpc", lambda name, payload, session_token=None: {
        "valid": True, "user_id": "cab-owner", "username": "cab_owner",
        "admin": True, "selected_business_id": business_id
    } if name == "cs240_get_web_session_context" and session_token == web_token
      else (_ for _ in ()).throw(AssertionError(f"Unexpected RPC: {name}")))

    headers = {"Authorization": "Bearer " + web_token}
    with TestClient(main.app) as client:
        status = client.get("/api/legacy/status", headers=headers)
        assert status.status_code == 200, status.text
        info = status.json()
        assert info.get("imported") or info.get("already_current"), info
        tables_response = client.get("/api/legacy/tables", headers=headers)
        assert tables_response.status_code == 200, tables_response.text
        tables = tables_response.json()
        table_names = {t["name"] for t in tables}
        assert {"Productos", "Familias", "Departamentos", "Ventas", "Ventas_Detalle", "Recepciones"} <= table_names
        assert "Usuarios" not in table_names

        products_response = client.get("/api/original/products", headers=headers)
        assert products_response.status_code == 200, products_response.text
        products = products_response.json()
        assert len(products) == 187
        assert sum(1 for p in products if p["active"]) > 0

        stock_response = client.get("/api/original/stock", headers=headers)
        assert stock_response.status_code == 200, stock_response.text
        assert len(stock_response.json()) == 374
        departments_response = client.get("/api/original/departments", headers=headers)
        assert departments_response.status_code == 200, departments_response.text
        assert len(departments_response.json()) == 2
        families_response = client.get("/api/original/families", headers=headers)
        assert families_response.status_code == 200, families_response.text
        assert len(families_response.json()) > 0

        daily_chart = client.get(
            "/api/original/sales/series?group_by=department&limit=100000", headers=headers
        )
        assert daily_chart.status_code == 200, daily_chart.text
        chart_rows = daily_chart.json()
        assert chart_rows and all(len(str(row["Periodo"])) == 10 for row in chart_rows)

        product_chart = client.get(
            "/api/original/sales/series?group_by=product&limit=100000", headers=headers
        )
        assert product_chart.status_code == 200, product_chart.text
        product_rows = product_chart.json()
        assert product_rows and all(row.get("SerieId") for row in product_rows)
        chosen_product = str(product_rows[0]["SerieId"])
        filtered_product = client.get(
            "/api/original/sales/series?group_by=product&recipe_ids=" + chosen_product,
            headers=headers
        )
        assert filtered_product.status_code == 200, filtered_product.text
        assert filtered_product.json()
        assert {str(row["SerieId"]) for row in filtered_product.json()} == {chosen_product}

        assert client.get("/api/original/sales/series?group_by=unknown", headers=headers).status_code == 400
        assert client.get("/api/original/sales/series?group_by=product&date_from=not-a-date", headers=headers).status_code == 400
        assert client.get("/api/original/sales/series?group_by=product&date_from=2026-12-31&date_to=2026-01-01", headers=headers).status_code == 400

        departments = departments_response.json()
        selected = [int(row["id"]) for row in departments]
        query = "&".join("department_ids=" + str(value) for value in selected)
        multi_chart = client.get(
            "/api/original/sales/series?group_by=department&" + query, headers=headers
        )
        assert multi_chart.status_code == 200, multi_chart.text
        assert multi_chart.json()
        assert {str(row["SerieId"]) for row in multi_chart.json()} <= {str(value) for value in selected}
        assert client.get(
            "/api/original/reports/ventas-pdf?group_by=all", headers=headers
        ).status_code == 404
        dash_response = client.get("/api/dashboard", headers=headers)
        assert dash_response.status_code == 200, dash_response.text
        dash = dash_response.json()
        assert dash["source"] == "data.CAB"
        assert dash["products"] > 0 and dash["sales_count"] == 14
        sensitive = client.get("/api/legacy/tables/Usuarios", headers=headers)
        assert sensitive.status_code == 403

        first = client.get("/api/v1/tables/Productos?offset=0&limit=100", headers=headers)
        second = client.get("/api/v1/tables/Productos?offset=100&limit=100", headers=headers)
        assert first.status_code == second.status_code == 200
        page1, page2 = first.json(), second.json()
        assert page1["total"] == 187
        assert len(page1["rows"]) == 100
        assert len(page2["rows"]) == 87
        assert page1["has_more"] is True
        assert page2["has_more"] is False

        # Business records are immutable through web/API writes, including valid payloads.
        assert client.post("/api/original/receipts", headers=headers, json={}).status_code == 403
        assert client.post("/api/original/sales", headers=headers, json={}).status_code == 403

    business_db = tmp_path / "platform-data" / "businesses" / business_id / "controlsystem240.sqlite3"
    with sqlite3.connect(business_db) as connection:
        assert connection.execute("SELECT COUNT(*) FROM legacy__Productos").fetchone()[0] == 187
    main._REQUEST_DB_PATH.set(None)


def test_startup_does_not_import_shared_cab_into_business_without_its_own_sync(monkeypatch, tmp_path):
    if not main.ACCESS_DB_PATH.is_file():
        pytest.skip("data.CAB is not mounted in this test environment")
    demo_id = os.getenv(
        "CS240_DEMO_BUSINESS_ID", "35f740e3-5d3e-49db-b26e-0fa7ca84b8c0"
    )
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")
    monkeypatch.setenv("CS240_HF_DATA_TOKEN", "")
    monkeypatch.setenv("CS240_DATA_REPO_ID", "")
    monkeypatch.setattr(main, "DATA_DIR", tmp_path / "isolated-data")
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "isolated-data" / "controlsystem240.sqlite3")
    main.DATA_DIR.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(main, "_RESTORED_BUSINESSES", set())
    monkeypatch.setattr(main, "_BUSINESS_DATA_SOURCES", {})
    monkeypatch.setattr(main, "_download_business_cab", lambda business_id: None)
    main._REQUEST_DB_PATH.set(None)

    with TestClient(main.app):
        business_db = main.DATA_DIR / "businesses" / demo_id / "controlsystem240.sqlite3"
        assert business_db.is_file(), "El arranque no creó el contenedor aislado del negocio."
        with sqlite3.connect(business_db) as connection:
            tables = {
                row[0] for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            assert "legacy__Productos" not in tables
            assert "products" in tables
        with sqlite3.connect(main.DB_PATH) as connection:
            platform_tables = {
                row[0] for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            assert "legacy__Productos" not in platform_tables
    main._REQUEST_DB_PATH.set(None)

def test_access_snapshot_is_isolated_between_two_businesses(monkeypatch, tmp_path):
    if not main.ACCESS_DB_PATH.is_file():
        pytest.skip("data.CAB is not mounted in this test environment")

    business_a, business_b = str(uuid.uuid4()), str(uuid.uuid4())
    token_a, token_b = "business-a-session", "business-b-session"
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")
    monkeypatch.setenv("CS240_HF_DATA_TOKEN", "")
    monkeypatch.setenv("CS240_DATA_REPO_ID", "")
    monkeypatch.setattr(main, "DATA_DIR", tmp_path / "tenant-isolation")
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "tenant-isolation" / "controlsystem240.sqlite3")
    main.DATA_DIR.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(main, "_RESTORED_BUSINESSES", set())
    monkeypatch.setattr(main, "_BUSINESS_DATA_SOURCES", {})
    monkeypatch.setattr(
        main, "_download_business_cab",
        lambda requested_business: Path(main.ACCESS_DB_PATH)
        if requested_business == business_a else None
    )
    main._REQUEST_DB_PATH.set(None)
    main.init_db()
    with main.db() as connection:
        for business_id, token, user_id in (
            (business_a, token_a, "owner-a"), (business_b, token_b, "owner-b")
        ):
            connection.execute(
                """INSERT INTO web_sessions(
                    token_hash,user_id,username,admin,expires_at,supabase_token,selected_business_id
                ) VALUES(?,?,?,?,?,?,?)""",
                (
                    hashlib.sha256(token.encode()).hexdigest(), user_id, user_id,
                    1, "2999-01-01T00:00:00+00:00", "supabase-" + user_id, business_id
                )
            )

    def fake_session_context(name, payload, session_token=None):
        if name == "cs240_get_web_session_context":
            contexts = {
                token_a: {"valid": True, "user_id": "owner-a", "username": "owner-a",
                          "admin": True, "selected_business_id": business_a},
                token_b: {"valid": True, "user_id": "owner-b", "username": "owner-b",
                          "admin": True, "selected_business_id": business_b},
            }
            return contexts.get(session_token, {"valid": False})
        raise AssertionError(f"Unexpected RPC: {name}")

    monkeypatch.setattr(main, "supabase_rpc", fake_session_context)

    with TestClient(main.app) as client:
        response_a = client.get(
            "/api/original/products", headers={"Authorization": "Bearer " + token_a}
        )
        response_b = client.get(
            "/api/original/products", headers={"Authorization": "Bearer " + token_b}
        )

    assert response_a.status_code == 200, response_a.text
    assert len(response_a.json()) == 187
    assert response_b.status_code == 503, response_b.text
    db_a = main.DATA_DIR / "businesses" / business_a / "controlsystem240.sqlite3"
    db_b = main.DATA_DIR / "businesses" / business_b / "controlsystem240.sqlite3"
    with sqlite3.connect(db_a) as connection:
        assert connection.execute("SELECT COUNT(*) FROM legacy__Productos").fetchone()[0] == 187
    with sqlite3.connect(db_b) as connection:
        assert connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Productos'"
        ).fetchone() is None
    main._REQUEST_DB_PATH.set(None)

