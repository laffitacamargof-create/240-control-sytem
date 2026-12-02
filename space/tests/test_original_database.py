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
        product_code = int(product["code"])
        dept_id = int(departments[0]["id"])
        before = next(x["stock"] for x in client.get("/api/original/stock").json()
                      if x["code"] == product_code and x["department_id"] == dept_id)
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

        # Exercise recipe-based sale posting and ingredient stock deduction.
        with main.db() as connection:
            stock_map = {(x["department_id"],x["code"]):x["stock"] for x in main.calculate_stock(connection)}
            selected = None
            for recipe in main.list_recipes(connection):
                if not main.as_true(recipe["Activa"]):
                    continue
                components = connection.execute("SELECT Departamento,Codigo,Cantidad FROM legacy__CartasTecnicas_Detalle WHERE CAST(IdCartaTecnica AS INTEGER)=?",(int(recipe["IdCartaTecnica"]),)).fetchall()
                if components and all(stock_map.get((int(float(x["Departamento"] or 0)),int(float(x["Codigo"] or 0))),0) >= float(x["Cantidad"] or 0)*0.01 for x in components):
                    selected = (recipe,components)
                    break
        assert selected is not None, "No active recipe has sufficient stock for the test quantity"
        recipe,components = selected
        sale = client.post("/api/original/sales", json={
            "department_id": int(float(recipe["Departamento"])),
            "notes": "temporary integration test",
            "items": [{"recipe_id": int(recipe["IdCartaTecnica"]), "quantity": 0.01}]
        })
        assert sale.status_code == 201, sale.text
        sale_id = sale.json()["id"]
        posted_sale = client.post("/api/original/sales/" + str(sale_id) + "/post")
        assert posted_sale.status_code == 200, posted_sale.text
        first_component = components[0]
        dept_code = (int(float(first_component["Departamento"])),int(float(first_component["Codigo"])))
        after_sale = {(x["department_id"],x["code"]):x["stock"] for x in client.get("/api/original/stock").json()}
        assert after_sale[dept_code] < stock_map[dept_code]
