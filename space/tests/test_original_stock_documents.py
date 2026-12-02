from fastapi.testclient import TestClient
from app import main

def test_original_product_and_stock_document_operations(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "stockdocs.sqlite3")
    with TestClient(main.app) as client:
        departments = client.get("/api/original/departments").json()
        assert len(departments) == 2
        um = client.get("/api/legacy/tables/UM?limit=1").json()["rows"][0]
        family = client.get("/api/legacy/tables/Familias?limit=1").json()["rows"][0]

        created = client.post("/api/original/products", json={
            "name":"CI TEMPORARY PRODUCT",
            "unit_id":int(um["IdUM"]),
            "family_id":int(family["IdFamilia"]),
            "unit_cost":2.5,
            "stock_min":0,
            "active":True
        })
        assert created.status_code == 201, created.text
        code = int(created.json()["product"]["Codigo"])
        updated = client.put("/api/original/products/"+str(code), json={
            "name":"CI TEMPORARY PRODUCT UPDATED",
            "unit_id":int(um["IdUM"]),
            "family_id":int(family["IdFamilia"]),
            "unit_cost":3.0,
            "stock_min":0,
            "active":True
        })
        assert updated.status_code == 200, updated.text
        assert client.delete("/api/original/products/"+str(code)).status_code == 200

        stock = client.get("/api/original/stock").json()
        origin = int(departments[0]["id"])
        destination = int(departments[1]["id"])
        candidate = next(x for x in stock if x["department_id"]==origin and x["stock"]>=1)
        code = int(candidate["code"])
        before_origin = candidate["stock"]

        waste = client.post("/api/original/stock-docs/mermas", json={
            "department_id":origin,"notes":"integration test",
            "items":[{"code":code,"quantity":0.1}]
        })
        assert waste.status_code == 201, waste.text
        waste_id = waste.json()["id"]
        assert client.post("/api/original/stock-docs/mermas/"+str(waste_id)+"/post").status_code == 200
        after_waste = next(x["stock"] for x in client.get("/api/original/stock").json()
                           if x["department_id"]==origin and x["code"]==code)
        assert abs(before_origin-after_waste-0.1)<1e-6

        before_destination = next(x["stock"] for x in client.get("/api/original/stock").json()
                                  if x["department_id"]==destination and x["code"]==code)
        transfer = client.post("/api/original/stock-docs/transferencias", json={
            "origin_department_id":origin,"department_id":destination,
            "notes":"integration test","items":[{"code":code,"quantity":0.1}]
        })
        assert transfer.status_code == 201, transfer.text
        transfer_id = transfer.json()["id"]
        assert client.post("/api/original/stock-docs/transferencias/"+str(transfer_id)+"/post").status_code == 200
        final = client.get("/api/original/stock").json()
        final_origin = next(x["stock"] for x in final if x["department_id"]==origin and x["code"]==code)
        final_destination = next(x["stock"] for x in final if x["department_id"]==destination and x["code"]==code)
        assert abs(after_waste-final_origin-0.1)<1e-6
        assert abs(final_destination-before_destination-0.1)<1e-6
