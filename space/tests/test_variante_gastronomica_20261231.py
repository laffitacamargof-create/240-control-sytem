"""Variante gastronomica Access: venta directa sin cartas tecnicas.

Los detalles referencian IdProducto (no Codigo), Productos lleva
Familia/IdUM y Salidas_Detalle lleva PVenta (no PCosto). Antes de este
arreglo Recepciones/Elaboraciones/Salidas/Mermas/Transferencias daban
Error 500, Top ventas y la grafica salian vacios, Compras por periodo
importe 0, Salidas por periodo vacio y el buscador de productos no
encontraba por codigo con ceros, familia ni departamento.
Revision en vivo 2026-12-31, negocio chocolatera.
"""
import sqlite3

from fastapi.testclient import TestClient

from app import main
from app.original_reports import (outputs_period, purchases_period,
                                  sales_quantity_timeseries, top_sales)

SCHEMA = """
CREATE TABLE legacy__Departamentos(IdDpto,Departamento);
CREATE TABLE legacy__Familias(IdFamilia,Familia,Especial);
CREATE TABLE legacy__UM(IdUM,UM);
CREATE TABLE legacy__Productos(IdProducto,Familia,Codigo,Nombre,IdUM,PCosto,PVenta,StockMin,Cocina,Activo);
CREATE TABLE legacy__Ventas(IdVenta,Departamento,Fecha,TotalEfectivo,Inventariada);
CREATE TABLE legacy__Ventas_Detalle(IdVenta,IdProducto,PVenta,Cantidad);
CREATE TABLE legacy__Recepciones(IdRecepcion,Fecha,Inventariada,Departamento,Documento,Observaciones);
CREATE TABLE legacy__Recepciones_Detalle(IdRecepcion,IdProducto,PCosto,Cantidad);
CREATE TABLE legacy__Salidas(IdSalida,Departamento,Cliente,Fecha,Inventariada,Observaciones);
CREATE TABLE legacy__Salidas_Detalle(IdSalida,IdProducto,PVenta,Cantidad);
CREATE TABLE legacy__Mermas(IdMerma,Departamento,Fecha,Inventariada,Observaciones);
CREATE TABLE legacy__Mermas_Detalle(IdMerma,IdProducto,PCosto,Cantidad);
CREATE TABLE legacy__Transferencias(IdTransferencia,Origen,Departamento,Fecha,Inventariada,Observaciones);
CREATE TABLE legacy__Transferencias_Detalle(IdTransferencia,IdProducto,PCosto,Cantidad);
CREATE TABLE legacy__Elaboraciones(IdElaboracion,Departamento,IdProducto);
CREATE TABLE legacy__Elaboraciones_Detalle(IdElaboracion,IdProducto,Cantidad);
CREATE TABLE legacy__Elaboraciones_Hechas(IdEH,Fecha,Departamento,IdProducto,Cantidad,Observaciones,Inventariada);
INSERT INTO legacy__Departamentos VALUES(5,'ALMACEN'),(6,'PISO DE VENTA');
INSERT INTO legacy__Familias VALUES(1,'BOMBONERIA','0');
INSERT INTO legacy__UM VALUES(1,'UNO');
INSERT INTO legacy__Productos VALUES(1,1,'000001','CARAMEL (9G)',1,67,400,0,0,'1');
INSERT INTO legacy__Productos VALUES(2,1,'000002','MIEL (10G)',1,10,100,0,0,'1');
INSERT INTO legacy__Ventas VALUES(1,6,'11/05/26 00:00:00',1200,'1');
INSERT INTO legacy__Ventas_Detalle VALUES(1,1,400,3);
INSERT INTO legacy__Recepciones VALUES(1,'05/22/25 00:00:00','1',6,'','');
INSERT INTO legacy__Recepciones_Detalle VALUES(1,1,67,30);
INSERT INTO legacy__Salidas VALUES(1,6,'CLUB','05/25/25 00:00:00','1','');
INSERT INTO legacy__Salidas_Detalle VALUES(1,1,400,2);
INSERT INTO legacy__Mermas VALUES(1,6,'05/24/25 00:00:00','1','');
INSERT INTO legacy__Mermas_Detalle VALUES(1,2,10,5);
INSERT INTO legacy__Transferencias VALUES(1,5,6,'05/24/25 00:00:00','1','');
INSERT INTO legacy__Transferencias_Detalle VALUES(1,1,67,9);
INSERT INTO legacy__Elaboraciones VALUES(1,6,1);
INSERT INTO legacy__Elaboraciones_Detalle VALUES(1,2,0.5);
INSERT INTO legacy__Elaboraciones_Hechas VALUES(1,'05/22/25 00:00:00',6,1,4,'','1');
"""


def _db():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c


def test_reportes_variante_gastronomica():
    c = _db()
    compras = purchases_period(c)
    assert compras and compras[0]["Importe"] == 67 * 30
    salidas = outputs_period(c)
    assert salidas and salidas[0]["Valor"] == 400 * 2
    top = top_sales(c)
    assert top and top[0]["Nombre"] == "CARAMEL (9G)"
    assert top[0]["Importe"] == 1200 and top[0]["Familia"] == "BOMBONERIA"
    for group, ids in (("product", {"recipe_ids": [1]}),
                       ("family", {"family_ids": ["1"]}),
                       ("department", {"department_ids": [6]})):
        series = sales_quantity_timeseries(c, group_by=group, **ids)
        assert series and series[0]["Cantidad"] == 3, (group, series)


def test_documentos_y_buscador_variante_gastronomica(tmp_path, monkeypatch):
    db_path = tmp_path / "gastro.sqlite3"
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    # Hermetico en CI: sin CAB demo el arranque no siembra tablas legacy
    # en la base temporal y la fixture gastronomica manda.
    monkeypatch.delenv("CS240_ACCESS_DB", raising=False)
    monkeypatch.setattr(main, "ACCESS_DB_PATH", tmp_path / "sin-demo.cab")
    monkeypatch.setattr(main, "DB_PATH", db_path)
    seed = sqlite3.connect(db_path)
    seed.executescript(SCHEMA)
    seed.commit()
    seed.close()
    with TestClient(main.app) as client:

        receipts = client.get("/api/original/receipts?limit=10")
        assert receipts.status_code == 200 and receipts.json()[0]["Importe"] == 67 * 30
        detail = client.get("/api/original/receipts/1")
        assert detail.status_code == 200
        assert detail.json()["items"][0]["Nombre"] == "CARAMEL (9G)"
        assert detail.json()["items"][0]["Familia"] == "BOMBONERIA"

        for doc_type, importe in (("salidas", 800), ("mermas", 50),
                                  ("transferencias", 67 * 9)):
            rows = client.get(f"/api/original/stock-docs/{doc_type}?limit=10")
            assert rows.status_code == 200, (doc_type, rows.text)
            assert rows.json()[0]["Importe"] == importe
            doc = client.get(f"/api/original/stock-docs/{doc_type}/1")
            assert doc.status_code == 200, (doc_type, doc.text)
            assert doc.json()["items"][0]["Importe"] == importe

        elaborations = client.get("/api/original/elaborations?limit=10")
        assert elaborations.status_code == 200
        assert elaborations.json()[0]["Producto"] == "CARAMEL (9G)"
        assert elaborations.json()[0]["Lineas"] == 1
        edetail = client.get("/api/original/elaborations/1")
        assert edetail.status_code == 200
        assert edetail.json()["items"][0]["Nombre"] == "MIEL (10G)"

        recipes = client.get("/api/original/recipes?active_only=false")
        assert recipes.status_code == 200 and len(recipes.json()) == 2
        recipe = client.get("/api/original/recipes/1")
        assert recipe.status_code == 200
        assert recipe.json()["components"][0]["name"] == "MIEL (10G)"

        for query in ("000001", "1", "CARAMEL", "BOMBONERIA", "ALMACEN"):
            found = client.get("/api/original/products", params={"q": query})
            assert found.status_code == 200
            assert any(r["name"] == "CARAMEL (9G)" for r in found.json()), query
