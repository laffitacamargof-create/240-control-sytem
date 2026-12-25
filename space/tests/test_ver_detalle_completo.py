"""Regresión 2026-12-24: «Ver detalle» debe dejar ver toda la información."""
import pathlib
import sqlite3

from fastapi.testclient import TestClient

from app import main

HTML = (pathlib.Path(__file__).resolve().parents[1] / "static" / "index.html").read_text(encoding="utf-8")


def test_detail_modal_scrolls_and_renders_all_sections():
    # CSS huérfano que dejaba el modal sin scroll.
    assert "}max-height:90vh;overflow:auto" not in HTML
    assert ".editorbox{background:#fff;width:min(620px,100%);max-height:calc(100dvh - 28px);overflow:auto" in HTML
    assert ".detail-table{overflow:auto;max-height:55dvh" in HTML
    assert ".detail-table thead th{position:sticky;top:0" in HTML
    assert ".detail-table tfoot td{position:sticky;bottom:0" in HTML
    # Columnas = unión de todas las filas, no solo la primera.
    assert "function detailColumns(rows)" in HTML
    assert "Object.keys(items[0]" not in HTML
    # Secciones extra del payload (extractions / inventory_lines) se pintan.
    assert "extraSections" in HTML
    assert "inventory_lines:'Líneas de inventario (códigos)'" in HTML
    assert "extractions:'Extracciones'" in HTML
    # Resumen sin filtrar Departamento y con agregados.
    assert "k!=='Departamento'" not in HTML
    assert "aggregates.TOTAL=itemsImporte-extractionTotal" in HTML
    # Cerrar vuelve a Cancelar para editores siguientes.
    assert "cancelBtn.textContent='Cancelar'" in HTML
    # Celdas de documentos con texto completo.
    assert "'<td title=\"'+esc(r[c])+'\">'" in HTML


def _seed(path):
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE legacy__Departamentos(IdDpto INTEGER, Departamento TEXT);
        CREATE TABLE legacy__Familias(IdFamilia INTEGER, Familia TEXT);
        CREATE TABLE legacy__UM(IdUM INTEGER, UM TEXT);
        CREATE TABLE legacy__Productos(Codigo INTEGER, Nombre TEXT, IdFamilia INTEGER, UM INTEGER, PCosto REAL);
        CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica INTEGER, Codigo TEXT, Nombre TEXT, Familia INTEGER, Departamento INTEGER, PVenta REAL, SalarioUnidad REAL, SalarioPorciento REAL);
        CREATE TABLE legacy__CartasTecnicas_Detalle(IdCartaTecnica INTEGER, Codigo INTEGER, Cantidad REAL, Departamento INTEGER);
        CREATE TABLE legacy__Ventas(IdVenta INTEGER, Fecha TEXT, Inventariada TEXT, Departamento INTEGER);
        CREATE TABLE legacy__Ventas_Detalle(IdVenta INTEGER, IdCartaTecnica INTEGER, PVenta REAL, Cantidad REAL);
        CREATE TABLE legacy__Ventas_Extracciones(IdVenta INTEGER, Cantidad REAL, Observaciones TEXT);
        CREATE TABLE legacy__Recepciones(IdRecepcion INTEGER, Fecha TEXT, Inventariada TEXT, Departamento INTEGER);
        CREATE TABLE legacy__Recepciones_Detalle(IdRecepcion INTEGER, Codigo INTEGER, Cantidad REAL, PCosto REAL);
        CREATE TABLE legacy__Salidas(IdSalida INTEGER, Fecha TEXT, Inventariada TEXT, Departamento INTEGER);
        CREATE TABLE legacy__Salidas_Detalle(IdSalida INTEGER, Codigo INTEGER, Cantidad REAL, PCosto REAL);
        CREATE TABLE legacy__Transferencias(IdTransferencia INTEGER, Fecha TEXT, Inventariada TEXT, Departamento INTEGER, Origen INTEGER);
        CREATE TABLE legacy__Transferencias_Detalle(IdTransferencia INTEGER, Codigo INTEGER, Cantidad REAL, PCosto REAL);
        CREATE TABLE legacy__CuentasCasa(IdCuentaCasa INTEGER, Fecha TEXT, Inventariada TEXT, Departamento INTEGER);
        CREATE TABLE legacy__CuentasCasa_Detalle(IdCuentaCasa INTEGER, IdCartaTecnica INTEGER, Cantidad REAL, PVenta REAL);
        CREATE TABLE legacy__CuentasCasa_Detalle_Codigos(IdCuentaCasa INTEGER, Codigo INTEGER, Cantidad REAL, Departamento INTEGER);
        INSERT INTO legacy__Departamentos VALUES(1,'PISO DE VENTA 1'),(2,'ALMACEN');
        INSERT INTO legacy__Familias VALUES(3,'Bebidas');
        INSERT INTO legacy__UM VALUES(1,'u');
        INSERT INTO legacy__Productos VALUES(5,'Arroz',3,1,10);
        INSERT INTO legacy__CartasTecnicas VALUES(10,'100','Cerveza',3,1,50,0,0);
        INSERT INTO legacy__CartasTecnicas_Detalle VALUES(10,5,2,1);
        INSERT INTO legacy__Ventas VALUES(1,'2026-08-10','True',1);
        INSERT INTO legacy__Ventas_Detalle VALUES(1,10,50,4);
        INSERT INTO legacy__Ventas_Extracciones VALUES(1,30,'caja');
        INSERT INTO legacy__Recepciones VALUES(3,'2026-08-10','True',2);
        INSERT INTO legacy__Recepciones_Detalle VALUES(3,5,7,10);
        INSERT INTO legacy__Salidas VALUES(7,'2026-08-10','True',1);
        INSERT INTO legacy__Salidas_Detalle VALUES(7,5,2,10);
        INSERT INTO legacy__Transferencias VALUES(8,'2026-08-10','True',1,2);
        INSERT INTO legacy__Transferencias_Detalle VALUES(8,5,3,10);
        INSERT INTO legacy__CuentasCasa VALUES(9,'2026-08-10','True',1);
        INSERT INTO legacy__CuentasCasa_Detalle VALUES(9,10,1,50);
        INSERT INTO legacy__CuentasCasa_Detalle_Codigos VALUES(9,5,2,1);
    """)
    con.commit(); con.close()


def _client(tmp_path, monkeypatch):
    db = tmp_path / "business.sqlite3"
    _seed(db)
    monkeypatch.setattr(main, "DB_PATH", db)
    monkeypatch.setattr(main, "ACCESS_DB_PATH", tmp_path / "no-data.CAB")
    main._REQUEST_DB_PATH.set(None)
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    return TestClient(main.app)


def test_detail_endpoints_return_complete_information(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        venta = client.get("/api/original/sales/1").json()
        assert venta["extractions"][0]["Cantidad"] == 30
        assert venta["extractions"][0]["Importe"] == 30
        assert venta["items"][0]["Unidad"] == "carta técnica"
        assert venta["items"][0]["PrecioCarta"] == 50
        assert venta["items"][0]["DepartamentoNombre"] == "PISO DE VENTA 1"
        assert venta["items"][0]["Familia"] == "Bebidas"

        recepcion = client.get("/api/original/receipts/3").json()
        assert recepcion["items"][0]["DepartamentoNombre"] == "ALMACEN"
        assert recepcion["items"][0]["Unidad"] == "u"
        assert recepcion["items"][0]["Importe"] == 70

        salida = client.get("/api/original/stock-docs/salidas/7").json()
        assert salida["items"][0]["DepartamentoNombre"] == "PISO DE VENTA 1"
        assert salida["items"][0]["ProductoNombre"] == "Arroz"

        transferencia = client.get("/api/original/stock-docs/transferencias/8").json()
        assert transferencia["items"][0]["OrigenNombre"] == "ALMACEN"
        assert transferencia["items"][0]["DestinoNombre"] == "PISO DE VENTA 1"

        cuenta = client.get("/api/original/recipe-docs/cuentas-casa/9").json()
        assert cuenta["inventory_lines"][0]["Codigo"] == 5
        assert cuenta["items"][0]["Unidad"] == "carta técnica"
        assert cuenta["items"][0]["PrecioCarta"] == 50
        assert cuenta["items"][0]["CartaTecnicaNombre"] == "Cerveza"


def test_extracciones_importe_y_placeholder_otros_gastos_en_interfaz():
    assert "normalizedExtractionRows" in HTML
    assert "Importe:Number(Cantidad??rest.Importe" in HTML
    assert "k==='extractions'?normalizedExtractionRows:v" in HTML
    assert "'otros-gastos':'Buscar por razón de gasto…'" in HTML
    assert "En <strong>Otros gastos</strong> el buscador es por razón de gasto" in HTML
    assert "columna <strong>Importe</strong>, con el total bajo esa columna" in HTML
