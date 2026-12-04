import io
import zipfile
import pytest
from fastapi.testclient import TestClient
from app import main


def test_classifier_import_replaces_only_units_and_families(tmp_path, monkeypatch):
    if not main.ACCESS_DB_PATH.is_file():
        pytest.skip("The original Access demo CAB is not available in this test environment.")
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "classifier-import.sqlite3")
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,"w",zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("clasificador.cab",main.ACCESS_DB_PATH.read_bytes())
    with TestClient(main.app) as client:
        before_products=client.get("/api/original/products?active=true").json()
        response=client.post(
            "/api/original/classifier/import",
            files={"file":("clasificador.zip",buffer.getvalue(),"application/zip")}
        )
        assert response.status_code==200,response.text
        result=response.json()
        assert result["units_imported"]>0
        assert result["families_imported"]>0
        after_products=client.get("/api/original/products?active=true").json()
        assert len(after_products)==len(before_products)
        units=client.get("/api/legacy/tables/UM?limit=1000").json()["rows"]
        families=client.get("/api/legacy/tables/Familias?limit=1000").json()["rows"]
        assert len(units)==result["units_imported"]
        assert len(families)==result["families_imported"]
