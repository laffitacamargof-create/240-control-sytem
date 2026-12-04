from fastapi.testclient import TestClient
from app import main

def test_original_recipe_create_update_and_delete(tmp_path, monkeypatch):
    monkeypatch.setattr(main,"DB_PATH",tmp_path/"recipes.sqlite3")
    with TestClient(main.app) as client:
        products=client.get("/api/original/products?active=true").json()
        departments=client.get("/api/original/departments").json()
        families=client.get("/api/legacy/tables/Familias?limit=100").json()["rows"]
        recipes=client.get("/api/original/recipes").json()
        next_code=str(max([int(x["Codigo"]) for x in recipes if str(x["Codigo"]).isdigit()] or [0])+1).zfill(6)
        product=products[0]
        created=client.post("/api/original/recipes",json={
            "code":next_code,"name":"CI TEMPORARY RECIPE",
            "department_id":int(departments[0]["id"]),
            "family_id":int(families[0]["IdFamilia"]),
            "price":12.5,"printer":0,"salary_unit":0,"salary_percent":0,
            "active":True,"kitchen":False,
            "components":[{"code":int(product["code"]),"department_id":int(departments[0]["id"]),"quantity":0.01}]
        })
        assert created.status_code==201,created.text
        recipe_id=created.json()["id"]
        detail=client.get("/api/original/recipes/"+str(recipe_id)).json()
        assert detail["recipe"]["Nombre"]=="CI TEMPORARY RECIPE"
        assert len(detail["components"])==1
        updated=client.put("/api/original/recipes/"+str(recipe_id),json={
            "code":next_code,"name":"CI TEMPORARY RECIPE UPDATED",
            "department_id":int(departments[0]["id"]),
            "family_id":int(families[0]["IdFamilia"]),
            "price":13.5,"printer":1,"salary_unit":0,"salary_percent":5,
            "active":True,"kitchen":True,
            "components":[{"code":int(product["code"]),"department_id":int(departments[0]["id"]),"quantity":0.02}]
        })
        assert updated.status_code==200,updated.text
        deleted=client.delete("/api/original/recipes/"+str(recipe_id))
        assert deleted.status_code==200,deleted.text


def test_associated_recipe_codes_create_update_delete_and_enforce_global_uniqueness(tmp_path, monkeypatch):
    monkeypatch.setattr(main,"DB_PATH",tmp_path/"associated-recipes.sqlite3")
    with TestClient(main.app) as client:
        recipes=client.get("/api/original/recipes").json()
        assert recipes
        recipe_id=int(recipes[0]["IdCartaTecnica"])
        code="CI-ASSOC-240"
        created=client.post("/api/original/recipes/"+str(recipe_id)+"/associated-codes",json={"code":code})
        assert created.status_code==201,created.text
        assert created.json()["Codigo"]==code
        listed=client.get("/api/original/recipes/"+str(recipe_id)+"/associated-codes")
        assert listed.status_code==200
        assert any(x["Codigo"]==code for x in listed.json())
        duplicate=client.post("/api/original/recipes/"+str(recipe_id)+"/associated-codes",json={"code":code})
        assert duplicate.status_code==400
        updated=client.put("/api/original/recipes/"+str(recipe_id)+"/associated-codes/"+code,json={"code":"CI-ASSOC-241"})
        assert updated.status_code==200,updated.text
        deleted=client.delete("/api/original/recipes/"+str(recipe_id)+"/associated-codes/CI-ASSOC-241")
        assert deleted.status_code==200,deleted.text
        assert not client.get("/api/original/recipes/"+str(recipe_id)+"/associated-codes").json()


def test_associated_recipe_code_cannot_duplicate_a_primary_recipe_code(tmp_path, monkeypatch):
    monkeypatch.setattr(main,"DB_PATH",tmp_path/"associated-conflict.sqlite3")
    with TestClient(main.app) as client:
        recipes=client.get("/api/original/recipes").json()
        assert len(recipes)>=2
        recipe_id=int(recipes[0]["IdCartaTecnica"])
        primary_code=str(recipes[1]["Codigo"])
        response=client.post("/api/original/recipes/"+str(recipe_id)+"/associated-codes",json={"code":primary_code})
        assert response.status_code==400
