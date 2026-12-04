from fastapi.testclient import TestClient
from app import main


def test_multi_line_receipt_draft_and_post_preserve_original_stock_and_cost_rules(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "multi-receipt.sqlite3")
    with TestClient(main.app) as client:
        department = client.get("/api/original/departments").json()[0]["id"]
        products = [p for p in client.get("/api/original/products?active=true").json() if p["unit_cost"] > 0]
        assert len(products) >= 2
        chosen = products[:2]
        before_stock = {p["code"]: next(x["stock"] for x in client.get("/api/original/stock").json()
                                         if x["code"] == p["code"] and x["department_id"] == department)
                        for p in chosen}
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
                           if x["code"] == p["code"] and x["department_id"] == department)
            assert current == before_stock[p["code"]]
        posted = client.post("/api/original/receipts/" + str(receipt_id) + "/post")
        assert posted.status_code == 200, posted.text
        after_products = {p["code"]: next(x for x in client.get("/api/original/products").json()
                                          if x["code"] == p["code"]) for p in chosen}
        for p in chosen:
            current = next(x["stock"] for x in client.get("/api/original/stock").json()
                           if x["code"] == p["code"] and x["department_id"] == department)
            assert abs(current - before_stock[p["code"]] - 2) < 1e-7
            assert abs(after_products[p["code"]]["unit_cost"] - payload["items"][chosen.index(p)]["unit_cost"]) < 1e-7


def test_multi_line_stock_movement_posts_each_line(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "multi-stock.sqlite3")
    with TestClient(main.app) as client:
        department = client.get("/api/original/departments").json()[0]["id"]
        stock = [x for x in client.get("/api/original/stock").json()
                 if x["department_id"] == department and x["stock"] >= 1]
        assert len(stock) >= 2
        chosen = stock[:2]
        before = {x["code"]: x["stock"] for x in chosen}
        created = client.post("/api/original/stock-docs/mermas", json={
            "department_id": department,
            "notes": "Two-line inventory movement",
            "items": [{"code": x["code"], "quantity": 0.1} for x in chosen]
        })
        assert created.status_code == 201, created.text
        detail = client.get("/api/original/stock-docs/mermas?limit=5")
        assert detail.status_code == 200
        posted = client.post("/api/original/stock-docs/mermas/" + str(created.json()["id"]) + "/post")
        assert posted.status_code == 200, posted.text
        after = {x["code"]: x["stock"] for x in client.get("/api/original/stock").json()
                 if x["department_id"] == department}
        for x in chosen:
            assert abs(before[x["code"]] - after[x["code"]] - 0.1) < 1e-7


def _two_recipes_with_available_components(client):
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
                   >= float(x["Cantidad"] or 0) * 0.001 for x in components):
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
