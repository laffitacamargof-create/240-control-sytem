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
