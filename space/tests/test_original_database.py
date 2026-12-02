import os
import pytest
from fastapi.testclient import TestClient
from app import main

def test_real_data_cab_bootstrap_and_original_views():
    if not main.ACCESS_DB_PATH.is_file():
        pytest.skip("data.CAB is not mounted in this test environment")
    with TestClient(main.app) as client:
        status = client.get("/api/legacy/status")
        assert status.status_code == 200
        info = status.json()
        assert info.get("imported") or info.get("already_current"), info
        tables = client.get("/api/legacy/tables").json()
        table_names = {t["name"] for t in tables}
        assert {"Productos","Familias","Departamentos","Ventas","Ventas_Detalle","Recepciones"} <= table_names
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
        # Validate the legacy username/password pair without printing either value.
        with main.db() as connection:
            user = connection.execute('SELECT Usuario,Clave FROM legacy__Usuarios LIMIT 1').fetchone()
        login = client.post("/api/auth/login", json={"username":user["Usuario"],"password":user["Clave"]})
        assert login.status_code == 200, login.text
        assert login.json()["user"]["username"] == user["Usuario"]

        # Verify the original receipt posting rule: drafts do not affect stock; posting does.
        departments = client.get("/api/original/departments").json()
        product = client.get("/api/original/products").json()[0]
        dept_id = departments[0]["id"]
        before = next(x["stock"] for x in client.get("/api/original/stock").json()
                      if x["code"] == product["code"] and x["department_id"] == dept_id)
        receipt = client.post("/api/original/receipts", json={
            "department_id": dept_id, "supplier": "CI validation",
            "notes": "temporary integration test",
            "items": [{"code": product["code"], "quantity": 2, "unit_cost": 1.25}]
        })
        assert receipt.status_code == 201, receipt.text
        receipt_id = receipt.json()["id"]
        draft_stock = next(x["stock"] for x in client.get("/api/original/stock").json()
                           if x["code"] == product["code"] and x["department_id"] == dept_id)
        assert draft_stock == before
        posted = client.post("/api/original/receipts/" + str(receipt_id) + "/post")
        assert posted.status_code == 200, posted.text
        after = next(x["stock"] for x in client.get("/api/original/stock").json()
                     if x["code"] == product["code"] and x["department_id"] == dept_id)
        assert abs(after - before - 2) < 1e-6
