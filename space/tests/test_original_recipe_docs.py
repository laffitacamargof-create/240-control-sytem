from fastapi.testclient import TestClient
from app import main

def test_recipe_consumption_documents_reduce_component_stock(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "recipe-docs.sqlite3")
    with TestClient(main.app) as client:
        departments = client.get("/api/original/departments").json()
        with main.db() as c:
            stock_map = {(x["department_id"],x["code"]):x["stock"] for x in main.calculate_stock(c)}
            chosen = None
            for recipe in main.list_recipes(c):
                if not main.as_true(recipe["Activa"]):
                    continue
                components = c.execute(
                    "SELECT Departamento,Codigo,Cantidad FROM legacy__CartasTecnicas_Detalle WHERE CAST(IdCartaTecnica AS INTEGER)=?",
                    (int(recipe["IdCartaTecnica"]),)
                ).fetchall()
                if components and all(
                    stock_map.get((int(float(x["Departamento"] or 0)),int(float(x["Codigo"] or 0))),0) >= float(x["Cantidad"] or 0)*0.001
                    for x in components
                ):
                    chosen=(recipe,components)
                    break
        assert chosen is not None
        recipe,components=chosen
        before={(int(float(x["Departamento"])),int(float(x["Codigo"]))):
                next(y["stock"] for y in client.get("/api/original/stock").json()
                     if y["department_id"]==int(float(x["Departamento"])) and y["code"]==int(float(x["Codigo"])))
                for x in components}

        for doc_type in ("mermas-ct","cuentas-casa"):
            response=client.post("/api/original/recipe-docs/"+doc_type,json={
                "department_id":int(float(recipe["Departamento"])),
                "notes":"integration test",
                "items":[{"recipe_id":int(recipe["IdCartaTecnica"]),"quantity":0.001}]
            })
            assert response.status_code==201,response.text
            doc_id=response.json()["id"]
            posted=client.post("/api/original/recipe-docs/"+doc_type+"/"+str(doc_id)+"/post")
            assert posted.status_code==200,posted.text

        after={(x["department_id"],x["code"]):x["stock"] for x in client.get("/api/original/stock").json()}
        for x in components:
            key=(int(float(x["Departamento"])),int(float(x["Codigo"])))
            assert after[key] < before[key]
