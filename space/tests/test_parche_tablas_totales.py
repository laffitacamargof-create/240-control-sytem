"""Regresiones del parche de tablas/totales Build 112."""
import sqlite3
from pathlib import Path

import app.main as main
from app.original_logic import list_original_products
from app.original_reports import inventory_ledger, purchases_period, sales_period

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
SW = (ROOT / "static" / "sw.js").read_text(encoding="utf-8")


def _db():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE legacy__Departamentos(IdDpto,Departamento);
    CREATE TABLE legacy__Familias(IdFamilia,Familia);
    CREATE TABLE legacy__UM(IdUM,UM);
    CREATE TABLE legacy__Productos(Codigo,Nombre,UM,PCosto,StockMin,Activo,IdFamilia);
    CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica,Codigo,Departamento,Familia,Nombre,PVenta,Printer,SalarioUnidad,SalarioPorciento,Activa,Cocina);
    CREATE TABLE legacy__CartasTecnicas_Detalle(IdCartaTecnica,Departamento,Codigo,Cantidad);
    CREATE TABLE legacy__Ventas(IdVenta,Fecha,Departamento,Inventariada,Cliente,Cajero,TotalEfectivo,TotalTransferencia);
    CREATE TABLE legacy__Ventas_Detalle(IdVenta,IdCartaTecnica,Cantidad,PVenta);
    CREATE TABLE legacy__Ventas_Detalle_Codigos(IdVenta,IdCartaTecnica,Departamento,Codigo,Cantidad);
    CREATE TABLE legacy__Ventas_Extracciones(IdVenta,Fecha,Tipo,Cantidad,Observaciones);
    CREATE TABLE legacy__Recepciones(IdRecepcion,Fecha,Departamento,Inventariada,Proveedor);
    CREATE TABLE legacy__Recepciones_Detalle(IdRecepcion,Codigo,Cantidad,PCosto);
    INSERT INTO legacy__Departamentos VALUES(1,'PISO DE VENTA 1'),(2,'ALMACEN');
    INSERT INTO legacy__Familias VALUES(1,'LIQUIDOS');
    INSERT INTO legacy__UM VALUES(1,'UNIDAD');
    INSERT INTO legacy__Productos VALUES(10,'AGUA 500 ML SUELTA',1,2.5,0,'true',1);
    INSERT INTO legacy__Productos VALUES(11,'RON',1,10,0,'true',1);
    INSERT INTO legacy__CartasTecnicas VALUES(100,'438703',1,1,'AGUA MINERAL 500ML BLISTER',20,0,0,0,'true','false');
    INSERT INTO legacy__CartasTecnicas VALUES(101,'900',1,1,'RON BLISTER',50,0,0,0,'true','false');
    INSERT INTO legacy__CartasTecnicas_Detalle VALUES(100,1,10,24);
    INSERT INTO legacy__CartasTecnicas_Detalle VALUES(101,1,11,1);
    INSERT INTO legacy__Ventas VALUES(1,'08/11/26',1,'true','','',100,0);
    INSERT INTO legacy__Ventas VALUES(2,'08/12/26',1,'true','','',50,0);
    INSERT INTO legacy__Ventas_Detalle VALUES(1,100,2,20);
    INSERT INTO legacy__Ventas_Detalle VALUES(1,101,1,50);
    INSERT INTO legacy__Ventas_Detalle VALUES(2,101,1,50);
    INSERT INTO legacy__Ventas_Detalle_Codigos VALUES(1,100,1,10,24);
    INSERT INTO legacy__Ventas_Extracciones VALUES(1,'08/11/26','caja',10,'');
    INSERT INTO legacy__Recepciones VALUES(1,'08/10/26',1,'true','P');
    INSERT INTO legacy__Recepciones_Detalle VALUES(1,10,100,2.5);
    INSERT INTO legacy__Recepciones_Detalle VALUES(1,11,5,10);
    """)
    return c


def test_frontend_totales_todas_las_tablas_y_vacio():
    for text in ("REPORT_TOTALS", "'compras-periodo':['Documentos','Importe','Unidades']",
                 "'ventas-periodo':['Documentos','Importe','Extracciones','TOTAL']",
                 "'salidas-periodo':['Documentos','Valor','Unidades']",
                 "'top-ventas':['Cantidad','Importe','Ventas']",
                 "No hay registros para mostrar.", "TOTAL 0,00",
                 "tfoot td{position:sticky;bottom:0", "#salesChartPanel{max-height:42dvh",
                 "Valor existencia", "totals[field]", "d.totals||null"):
        assert text in INDEX, text
    assert "offline-v45" in SW
    assert "^tc$" in INDEX  # TC con 2 decimales, no 665.0000
    assert "queda fija al pie de la tabla" in INDEX
    for boton in ("Movimientos", "Reportes", "Existencias", "Punto de venta", "Recepciones", "Transferencias", "Ventas", "Salidas", "Actualizar"):
        assert boton in INDEX, boton
    assert ">Aplicaciones<" not in INDEX
    assert "openGroup('Reportes',event)" in INDEX
    assert "event.stopPropagation()" in INDEX
    assert INDEX.count('oninput="convertCurrency()"') >= 5
    assert "['Producto','Código','Familia','Departamento'" in INDEX  # Producto primero


def test_productos_valor_existencia_y_departamento():
    rows = list_original_products(_db())
    agua = next(r for r in rows if r["code"] == 10)
    assert "PISO DE VENTA 1" in agua["departments"]
    assert agua["stock_value"] == round(agua["stock_total"] * 2.5, 2)


def test_periodos_q_filtra_detalle_antes_de_agregar():
    c = _db()
    ventas = sales_period(c, q="agua")
    assert sum(r["Importe"] for r in ventas) == 40
    assert sum(r["Extracciones"] for r in ventas) == 0
    assert sum(r["Importe"] for r in sales_period(c, q="10")) == 40
    compras = purchases_period(c, q="agua")
    assert sum(r["Importe"] for r in compras) == 250
    assert sum(r["Unidades"] for r in compras) == 100


def test_submayor_saldo_inicial_y_costo_venta():
    c = _db()
    events = inventory_ledger(c, code=10, department_id=1, date_from="2026-08-11")
    assert events[0]["Tipo"] == "Saldo inicial"
    assert events[0]["Cantidad"] == 100
    venta = next(e for e in events if e["Tipo"] == "Venta")
    assert venta["Costo unitario"] == 2.5
    assert events[-1]["Saldo"] == 100 - 48


def test_report_page_totales_top_existencias_vacio_y_no_lista(monkeypatch):
    datos = {
        "top-ventas": [{"Cantidad": 3, "Importe": 90, "Ventas": 2}],
        "existencias": [
            {"code": 1, "active": True, "stock": 5, "stock_value": 10},
            {"code": 2, "active": False, "stock": 7, "stock_value": 14},
        ],
        "ventas-periodo": [],
    }
    monkeypatch.setattr(main, "original_report", lambda tipo, **k: list(datos[tipo]))
    assert main._original_report_page("top-ventas")["totals"]["Ventas"] == 2
    ex = main._original_report_page("existencias")
    assert ex["total"] == 1 and ex["totals"] == {"stock": 5.0, "stock_value": 10.0}
    assert main._original_report_page("ventas-periodo")["totals"] == {
        "Documentos": 0.0, "Importe": 0.0, "Extracciones": 0.0, "TOTAL": 0.0}
    monkeypatch.setattr(main, "original_report", lambda tipo, **k: {"Documentos": 1, "Importe": 8, "Extracciones": 3, "TOTAL": 5})
    no_lista = main._original_report_page("ventas-periodo")
    assert no_lista["totals"] == {"Documentos": 1.0, "Importe": 8.0, "Extracciones": 3.0, "TOTAL": 5.0}


def test_mcp_schema_q_fechas_y_totales_tabla(monkeypatch, tmp_path):
    tool = next(t for t in main._mcp_tools() if t["name"] == "get_original_business_report")
    props = tool["inputSchema"]["properties"]
    assert {"q", "date_from", "date_to"} <= set(props)
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "mcp.sqlite3")
    main.init_db()
    with main.db() as connection:
        connection.execute("CREATE TABLE legacy__Ventas_Detalle (IdVenta INTEGER, Cantidad REAL, PVenta REAL)")
        connection.executemany("INSERT INTO legacy__Ventas_Detalle VALUES(?,?,?)",
                               [(1, 2, 10), (2, 3, 20)])
    result = main._mcp_query_table("Ventas_Detalle", limit=1)
    assert result["total"] == 2 and len(result["rows"]) == 1
    assert result["totals"]["Cantidad"] == 5
    assert result["totals"]["PVenta"] == 30


def test_ventas_lineas_cantidad_sin_perder_centavo(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "ventas.sqlite3")
    main.init_db()
    with main.db() as c:
        c.executescript("""
        CREATE TABLE legacy__Departamentos(IdDpto,Departamento);
        CREATE TABLE legacy__Ventas(IdVenta,Fecha,Departamento,Inventariada,Cliente,Cajero,TotalEfectivo,TotalTransferencia);
        CREATE TABLE legacy__Ventas_Detalle(IdVenta,IdCartaTecnica,Cantidad,PVenta);
        CREATE TABLE legacy__Ventas_Extracciones(IdVenta,Cantidad);
        CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica,Codigo,Nombre,Departamento,Familia,SalarioUnidad,SalarioPorciento);
        CREATE TABLE legacy__Familias(IdFamilia,Familia);
        INSERT INTO legacy__Departamentos VALUES(1,'PISO');
        INSERT INTO legacy__Familias VALUES(1,'LIQUIDOS');
        INSERT INTO legacy__CartasTecnicas VALUES(100,'438703','AGUA BLISTER',1,1,0,0);
        INSERT INTO legacy__Ventas VALUES(1,'2026-08-11',1,'true','','',0,0);
        INSERT INTO legacy__Ventas VALUES(2,'2026-08-11',1,'true','','',0,0);
        INSERT INTO legacy__Ventas_Detalle VALUES(1,100,1,0.004);
        INSERT INTO legacy__Ventas_Detalle VALUES(2,100,2,0.002);
        """)
    rows = main.original_sales(limit=100)
    assert sum(r["Lineas"] for r in rows) == 2
    assert sum(r["Cantidad"] for r in rows) == 3
    assert round(sum(r["Importe"] for r in rows), 2) == 0.01
    detail = main.original_sale_detail(1)
    assert detail["header"]["DepartamentoNombre"] == "PISO"
    assert detail["items"][0]["Familia"] == "LIQUIDOS"
    assert detail["items"][0]["Importe"] == 0.004
