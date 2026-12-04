from fastapi.testclient import TestClient
from app import main

def test_elaboration_consumes_components_and_adds_finished_product(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "elaborations.sqlite3")
    with TestClient(main.app) as client:
        departments=client.get("/api/original/departments").json()
        origin=int(departments[0]["id"])
        destination=int(departments[1]["id"])
        stock=client.get("/api/original/stock").json()
        component=next(x for x in stock if x["department_id"]==origin and x["stock"]>=1)
        um=client.get("/api/legacy/tables/UM?limit=1").json()["rows"][0]
        family=client.get("/api/legacy/tables/Familias?limit=1").json()["rows"][0]
        product=client.post("/api/original/products",json={
            "name":"CI FINISHED GOOD","unit_id":int(um["IdUM"]),
            "family_id":int(family["IdFamilia"]),"unit_cost":1.0,"stock_min":0,"active":True
        })
        assert product.status_code==201,product.text
        output_code=int(product.json()["product"]["Codigo"])
        initial_output_cost=next(x["unit_cost"] for x in client.get("/api/original/products").json() if x["code"]==output_code)
        component_cost=float(component["unit_cost"])
        created=client.post("/api/original/elaborations",json={
            "output_code":output_code,"department_id":destination,"output_quantity":1,
            "notes":"integration test",
            "items":[{"code":component["code"],"department_id":origin,"quantity":0.1}]
        })
        assert created.status_code==201,created.text
        elaboration_id=created.json()["id"]
        draft_output_cost=next(x["unit_cost"] for x in client.get("/api/original/products").json() if x["code"]==output_code)
        assert draft_output_cost==initial_output_cost
        posted=client.post("/api/original/elaborations/"+str(elaboration_id)+"/post")
        assert posted.status_code==200,posted.text
        after=client.get("/api/original/stock").json()
        component_after=next(x["stock"] for x in after if x["department_id"]==origin and x["code"]==component["code"])
        output_after=next(x["stock"] for x in after if x["department_id"]==destination and x["code"]==output_code)
        assert abs(component["stock"]-component_after-0.1)<1e-6
        assert output_after>=1
        final_output_cost=next(x["unit_cost"] for x in client.get("/api/original/products").json() if x["code"]==output_code)
        assert abs(final_output_cost-component_cost*0.1)<1e-6
