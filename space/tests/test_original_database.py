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
        assert client.post("/api/original/receipts", json={}).status_code == 405
        assert client.post("/api/original/sales", json={}).status_code == 405

        # Login is verified by the Supabase RPC (cs240_login_with_password);
        # mock it so CI needs no live auth service. Credentials are not printed.
        with main.db() as connection:
            user = connection.execute(
                "SELECT Usuario,Clave FROM legacy__Usuarios LIMIT 1"
            ).fetchone()
        business = {"id": "demo-business", "name": "mi primer negocio"}

        def fake_rpc(name, payload, session_token=None):
            if name == "cs240_login_with_password":
                assert payload["p_username"] == user["Usuario"]
                assert payload["p_password"] == user["Clave"]
                return {"access_token": "test-session-token",
                        "user": {"id": "demo-user", "username": user["Usuario"],
                                 "admin": True}}
            if name == "cs240_list_chain_businesses":
                return [business]
            if name == "cs240_select_business":
                assert payload["p_business_id"] == business["id"]
                return {"success": True, "business": business}
            raise AssertionError(f"Unexpected RPC: {name}")

        monkeypatch.setattr(main, "supabase_rpc", fake_rpc)
        monkeypatch.setattr(main, "_download_business_cab",
                            lambda business_id: main.ACCESS_DB_PATH)
        login = client.post("/api/auth/login", json={
            "username": user["Usuario"], "password": user["Clave"]
        })
        assert login.status_code == 200, login.text
        assert login.json()["user"]["username"] == user["Usuario"]
        businesses = login.json().get("businesses") or []
        assert businesses, "La cuenta de prueba debe tener al menos un establecimiento del negocio."
        access_token = login.json()["access_token"]
        monkeypatch.setenv("CS240_AUTH_REQUIRED", "1")
        auth_headers = {"Authorization": f"Bearer {access_token}"}
        selected = client.post("/api/auth/select-business", headers=auth_headers,
                               json={"business_id": businesses[0]["id"]})
        assert selected.status_code == 200, selected.text
        assert selected.json()["data_ready"] is True, selected.json()
        assert selected.json()["data_source"] in {"huggingface_dataset", "demo_fallback"}, selected.json()
        business_dashboard = client.get("/api/dashboard", headers=auth_headers)
        assert business_dashboard.status_code == 200
        assert business_dashboard.json()["products"] == 186  # one legacy product is inactive
        business_status = client.get("/api/legacy/status", headers=auth_headers)
        assert business_status.status_code == 200
        assert business_status.json()["table_count"] == 43
