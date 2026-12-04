from fastapi.testclient import TestClient
from app import main


def test_multi_line_receipt_draft_and_post_preserve_original_stock_and_cost_rules(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "multi-receipt.sqlite3")
    with TestClient(main.app) as client:
        products = [p for p in client.get("/api/original/products?active=true").json() if p["unit_cost"] > 0]
        stock_rows = client.get("/api/original/stock").json()
        departments = sorted({x["department_id"] for x in stock_rows}, key=str)
        selected = None
        for department_id in departments:
            available_rows = {str(x["code"]): x for x in stock_rows if str(x["department_id"]) == str(department_id)}
            candidates = [p for p in products if str(p["code"]) in available_rows]
            if len(candidates) >= 2:
                selected = (department_id, candidates[:2], available_rows)
                break
        assert selected is not None, "No department has two catalog products in the stock view"
        department, chosen, stock_index = selected
        before_stock = {p["code"]: float(stock_index[str(p["code"])]["stock"]) for p in chosen}
        before_cost = {p["code"]: p["unit_cost"] for p in chosen}
        payload = {
            "department_id": department, "supplier": "Multi-line integration",
            "notes": "Draft must not alter stock or product cost",
            "items": [
                {"code": p["code"], "quantity": 2, "unit_cost": before_cost[p["code"]] + 1}
                for p in chosen
            ]
        }
        created = client.post("/api/original/receipts", json=payload)
        assert created.status_code == 201, created.text
        receipt_id = created.json()["id"]
        draft = client.get("/api/original/receipts/" + str(receipt_id)).json()
        assert len(draft["items"]) == 2
        after_draft_products = {p["code"]: next(x for x in client.get("/api/original/products").json()
                                               if x["code"] == p["code"]) for p in chosen}
        assert {code: row["unit_cost"] for code, row in after_draft_products.items()} == before_cost
        for p in chosen:
            current = next(x["stock"] for x in client.get("/api/original/stock").json()
                           if str(x["code"]) == str(p["code"]) and str(x["department_id"]) == str(department))
            assert current == before_stock[p["code"]]
        posted = client.post("/api/original/receipts/" + str(receipt_id) + "/post")
        assert posted.status_code == 200, posted.text
        after_products = {p["code"]: next(x for x in client.get("/api/original/products").json()
                                          if x["code"] == p["code"]) for p in chosen}
        for p in chosen:
            current = next(x["stock"] for x in client.get("/api/original/stock").json()
                           if str(x["code"]) == str(p["code"]) and str(x["department_id"]) == str(department))
            assert abs(current - before_stock[p["code"]] - 2) < 1e-7
            assert abs(after_products[p["code"]]["unit_cost"] - payload["items"][chosen.index(p)]["unit_cost"]) < 1e-7


def test_multi_line_stock_movement_posts_each_line(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "multi-stock.sqlite3")
    with TestClient(main.app) as client:
        stock_rows = client.get("/api/original/stock").json()
        products = client.get("/api/original/products?active=true").json()
        departments = sorted({str(x["department_id"]) for x in stock_rows})
        selected = None
        for department in departments:
            available = {str(x["code"]): x for x in stock_rows if str(x["department_id"]) == department}
            candidates = [p for p in products if str(p["code"]) in available]
            if len(candidates) >= 2:
                selected = (department, candidates[:2])
                break
        assert selected is not None, "No department has two products in the original stock view"
        department, chosen_products = selected
        receipt = client.post("/api/original/receipts", json={
            "department_id": int(department), "supplier": "Movement test seed",
            "items": [{"code": p["code"], "quantity": 2, "unit_cost": p["unit_cost"]} for p in chosen_products]
        })
        assert receipt.status_code == 201, receipt.text
        assert client.post("/api/original/receipts/" + str(receipt.json()["id"]) + "/post").status_code == 200
        stock = [x for x in client.get("/api/original/stock").json()
                 if str(x["department_id"]) == department and str(x["code"]) in {str(p["code"]) for p in chosen_products}]
        chosen = stock
        assert len(chosen) == 2
        before = {str(x["code"]): x["stock"] for x in chosen}
        created = client.post("/api/original/stock-docs/mermas", json={
            "department_id": int(department),
            "notes": "Two-line inventory movement",
            "items": [{"code": x["code"], "quantity": 0.1} for x in chosen]
        })
        assert created.status_code == 201, created.text
        detail = client.get("/api/original/stock-docs/mermas?limit=5")
        assert detail.status_code == 200
        posted = client.post("/api/original/stock-docs/mermas/" + str(created.json()["id"]) + "/post")
        assert posted.status_code == 200, posted.text
        after = {x["code"]: x["stock"] for x in client.get("/api/original/stock").json()
                 if str(x["department_id"]) == str(department)}
        for x in chosen:
            assert abs(before[str(x["code"])] - after[x["code"]] - 0.1) < 1e-7


def _two_recipes_with_available_components(client, quantity=0.001):
    with main.db() as connection:
        stock = {(x["department_id"], x["code"]): x["stock"] for x in main.calculate_stock(connection)}
        selected = []
        for recipe in main.list_recipes(connection):
            if not main.as_true(recipe["Activa"]):
                continue
            components = connection.execute(
                "SELECT Departamento,Codigo,Cantidad FROM legacy__CartasTecnicas_Detalle WHERE CAST(IdCartaTecnica AS INTEGER)=?",
                (int(recipe["IdCartaTecnica"]),)
            ).fetchall()
            if not components:
                continue
            if all(stock.get((int(float(x["Departamento"] or 0)), int(float(x["Codigo"] or 0))), 0)
                   >= float(x["Cantidad"] or 0) * quantity for x in components):
                selected.append((recipe, components))
            if len(selected) == 2:
                break
    assert len(selected) == 2
    return selected


def test_multi_line_sale_is_posted_as_one_inventory_transaction(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "multi-sale.sqlite3")
    with TestClient(main.app) as client:
        selected = _two_recipes_with_available_components(client)
        items = [{"recipe_id": int(row[0]["IdCartaTecnica"]), "quantity": 0.001}
                 for row in selected]
        created = client.post("/api/original/sales", json={
            "department_id": int(float(selected[0][0]["Departamento"])),
            "items": items, "total_cash": 0, "total_transfer": 0
        })
        assert created.status_code == 201, created.text
        sale_id = created.json()["id"]
        detail = client.get("/api/original/sales/" + str(sale_id)).json()
        assert len(detail["items"]) == 2
        posted = client.post("/api/original/sales/" + str(sale_id) + "/post")
        assert posted.status_code == 200, posted.text
        detail = client.get("/api/original/sales/" + str(sale_id)).json()
        assert len(detail["items"]) == 2
        assert detail["header"]["Inventariada"] in ("True", "true", "1", "-1")


def test_multi_line_recipe_consumption_document_posts_all_recipes(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "multi-recipe-consumption.sqlite3")
    with TestClient(main.app) as client:
        selected = _two_recipes_with_available_components(client)
        items = [{"recipe_id": int(row[0]["IdCartaTecnica"]), "quantity": 0.001}
                 for row in selected]
        created = client.post("/api/original/recipe-docs/mermas-ct", json={
            "department_id": int(float(selected[0][0]["Departamento"])),
            "items": items, "notes": "Two recipe consumption lines"
        })
        assert created.status_code == 201, created.text
        doc_id = created.json()["id"]
        posted = client.post("/api/original/recipe-docs/mermas-ct/" + str(doc_id) + "/post")
        assert posted.status_code == 200, posted.text
        detail = client.get("/api/original/recipe-docs/mermas-ct?limit=10")
        assert detail.status_code == 200


def test_consignment_payments_are_cumulative_and_bounded_by_sale_total(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "consignment-payments.sqlite3")
    with TestClient(main.app) as client:
        recipe = next(x for x in client.get("/api/original/recipes").json()
                      if str(x.get("Activa")).lower() in ("true", "1", "-1", "yes") and float(x.get("PVenta") or 0) > 0)
        price = float(recipe["PVenta"])
        created = client.post("/api/original/sales", json={
            "department_id": int(float(recipe["Departamento"])),
            "consignment": True, "client": "CI client", "delivered_to": "CI receiver",
            "items": [{"recipe_id": int(recipe["IdCartaTecnica"]), "quantity": 1, "unit_price": price}],
            "total_cash": 0, "total_transfer": 0
        })
        assert created.status_code == 201, created.text
        sale_id = created.json()["id"]
        partial = client.post("/api/original/sales/" + str(sale_id) + "/pay?amount=" + str(price / 2))
        assert partial.status_code == 200, partial.text
        lower = client.post("/api/original/sales/" + str(sale_id) + "/pay?amount=" + str(price / 4))
        assert lower.status_code == 400, lower.text
        over = client.post("/api/original/sales/" + str(sale_id) + "/pay?amount=" + str(price * 1.1))
        assert over.status_code == 400, over.text
        full = client.post("/api/original/sales/" + str(sale_id) + "/pay?amount=" + str(price))
        assert full.status_code == 200, full.text


def test_sale_extractions_are_saved_and_reduce_net_total_without_rewriting_gross_lines(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "sale-extractions.sqlite3")
    with TestClient(main.app) as client:
        recipe = next(x for x in client.get("/api/original/recipes").json()
                      if str(x.get("Activa")).lower() in ("true", "1", "-1", "yes") and float(x.get("PVenta") or 0) > 0)
        price = float(recipe["PVenta"])
        created = client.post("/api/original/sales", json={
            "department_id": int(float(recipe["Departamento"])),
            "items": [{"recipe_id": int(recipe["IdCartaTecnica"]), "quantity": 1, "unit_price": price}],
            "total_cash": price - 2, "total_transfer": 0,
            "extractions": [{"type": "Retiro autorizado", "amount": 2, "notes": "CI extraction"}]
        })
        assert created.status_code == 201, created.text
        sale_id = created.json()["id"]
        detail = client.get("/api/original/sales/" + str(sale_id)).json()
        assert len(detail["extractions"]) == 1
        assert detail["extractions"][0]["Tipo"] == "Retiro autorizado"
        rows = client.get("/api/original/sales?limit=10").json()
        row = next(x for x in rows if int(x["IdVenta"]) == sale_id)
        assert abs(float(row["Importe"]) - price) < 1e-7
        assert abs(float(row["Extracciones"]) - 2) < 1e-7
        assert abs(float(row["TOTAL"]) - (price - 2)) < 1e-7


def test_repeated_recipe_lines_do_not_multiply_component_stock_deduction(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "duplicate-recipe-lines.sqlite3")
    with TestClient(main.app) as client:
        recipe, components = _two_recipes_with_available_components(client, quantity=0.003)[0]
        recipe_id = int(recipe["IdCartaTecnica"])
        department_id = int(float(recipe["Departamento"]))
        before = {(x["department_id"], x["code"]): x["stock"] for x in client.get("/api/original/stock").json()}
        created = client.post("/api/original/sales", json={
            "department_id": department_id,
            "items": [
                {"recipe_id": recipe_id, "quantity": 0.001, "unit_price": float(recipe["PVenta"] or 0)},
                {"recipe_id": recipe_id, "quantity": 0.002, "unit_price": float(recipe["PVenta"] or 0)}
            ],
            "total_cash": 0, "total_transfer": 0
        })
        assert created.status_code == 201, created.text
        sale_id = created.json()["id"]
        posted = client.post("/api/original/sales/" + str(sale_id) + "/post")
        assert posted.status_code == 200, posted.text
        after = {(x["department_id"], x["code"]): x["stock"] for x in client.get("/api/original/stock").json()}
        expected = {}
        for component in components:
            key = (int(float(component["Departamento"])), int(float(component["Codigo"])))
            expected[key] = expected.get(key, 0.0) + float(component["Cantidad"] or 0) * 0.003
        for key, quantity in expected.items():
            assert abs(before[key] - after[key] - quantity) < 1e-7
        with main.db() as connection:
            bridge_count = connection.execute(
                "SELECT COUNT(*) FROM legacy__Ventas_Detalle_Codigos WHERE CAST(IdVenta AS INTEGER)=?",
                (sale_id,)
            ).fetchone()[0]
        assert bridge_count == len(components)


def test_repeated_recipe_lines_are_collapsed_in_recipe_consumption_documents(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "duplicate-consumption-lines.sqlite3")
    with TestClient(main.app) as client:
        recipe, _components = _two_recipes_with_available_components(client, quantity=0.003)[0]
        recipe_id = int(recipe["IdCartaTecnica"])
        created = client.post("/api/original/recipe-docs/mermas-ct", json={
            "department_id": int(float(recipe["Departamento"])),
            "items": [
                {"recipe_id": recipe_id, "quantity": 0.001},
                {"recipe_id": recipe_id, "quantity": 0.002}
            ]
        })
        assert created.status_code == 201, created.text
        rows = client.get("/api/original/recipe-docs/mermas-ct?limit=10").json()
        document = next(x for x in rows if int(x["IdMermaCT"]) == created.json()["id"])
        assert document["Lineas"] == 1
        posted = client.post("/api/original/recipe-docs/mermas-ct/" + str(created.json()["id"]) + "/post")
        assert posted.status_code == 200, posted.text


def test_sale_inventory_check_matches_original_recipe_component_formula(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "sale-inventory-check.sqlite3")
    with TestClient(main.app) as client:
        recipe, components = _two_recipes_with_available_components(client)[0]
        quantity = 0.25
        created = client.post("/api/original/sales", json={
            "department_id": int(float(recipe["Departamento"])),
            "items": [{"recipe_id": int(recipe["IdCartaTecnica"]), "quantity": quantity,
                       "unit_price": float(recipe["PVenta"] or 0)}],
            "total_cash": 0, "total_transfer": 0
        })
        assert created.status_code == 201, created.text
        sale_id = created.json()["id"]
        response = client.get("/api/original/sales/" + str(sale_id) + "/inventory-check")
        assert response.status_code == 200, response.text
        expected = {}
        for component in components:
            key = (int(float(component["Departamento"])), int(float(component["Codigo"])))
            expected[key] = expected.get(key, 0.0) + float(component["Cantidad"] or 0) * quantity
        actual = {(x["department_id"], x["code"]): x for x in response.json()}
        assert set(actual) == set(expected)
        for key, needed in expected.items():
            assert abs(actual[key]["quantity_required"] - needed) < 1e-7
