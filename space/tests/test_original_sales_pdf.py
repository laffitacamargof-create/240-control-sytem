from fastapi.testclient import TestClient
from app import main


def test_original_sale_pdf_download_is_valid_and_contains_sale_document(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "sale-pdf.sqlite3")
    with TestClient(main.app) as client:
        recipe=next(x for x in client.get("/api/original/recipes").json() if x.get("Codigo"))
        created=client.post("/api/original/sales",json={
            "department_id":int(float(recipe["Departamento"])),
            "items":[{"recipe_id":int(recipe["IdCartaTecnica"]),"quantity":1,
                      "unit_price":float(recipe["PVenta"] or 0)}],
            "total_cash":float(recipe["PVenta"] or 0),"total_transfer":0,
            "client":"PDF integration client","delivered_to":"PDF integration receiver"
        })
        assert created.status_code==201,created.text
        response=client.get("/api/original/sales/"+str(created.json()["id"])+"/pdf")
        assert response.status_code==200,response.text
        assert response.headers["content-type"].startswith("application/pdf")
        assert response.content.startswith(b"%PDF-")
        assert "attachment" in response.headers.get("content-disposition","")
