"""Build 43/46: fechas legacy mm/dd, codigo producto/carta, departamento del
documento, grafica 3 dimensiones, IPV sin duplicados ni -0, Ayuda/CSS."""
import sqlite3, pathlib
from app.original_reports import (sales_period, top_sales, sales_detail,
    sales_quantity_timeseries, inventory_value, _normalize_legacy_date)

def db():
    c = sqlite3.connect(':memory:'); c.row_factory = sqlite3.Row
    c.executescript('''
    CREATE TABLE legacy__Departamentos(IdDpto,Departamento);
    CREATE TABLE legacy__Familias(IdFamilia,Familia);
    CREATE TABLE legacy__UM(IdUM,UM);
    CREATE TABLE legacy__Productos(Codigo,Nombre,UM,PCosto,StockMin,Activo,IdFamilia);
    CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica,Codigo,Nombre,Departamento,Familia,IdFamilia);
    CREATE TABLE legacy__CartasTecnicas_Detalle(IdCartaTecnica,Codigo,Cantidad,Departamento);
    CREATE TABLE legacy__Ventas(IdVenta,Fecha,Departamento,Inventariada);
    CREATE TABLE legacy__Ventas_Detalle(IdVenta,IdCartaTecnica,Cantidad,PVenta);
    CREATE TABLE legacy__Ventas_Extracciones(IdVenta,Cantidad);
    CREATE TABLE legacy__Recepciones(IdRecepcion,Fecha,Departamento,Inventariada);
    CREATE TABLE legacy__Recepciones_Detalle(IdRecepcion,Codigo,Cantidad,PCosto);
    INSERT INTO legacy__Departamentos VALUES(1,'PISO DE VENTA 1'),(2,'ALMACEN');
    INSERT INTO legacy__Familias VALUES(1,'MERCADO'),(2,'LIQUIDOS');
    INSERT INTO legacy__UM VALUES(1,'U');
    INSERT INTO legacy__Productos VALUES(2,'ACEITE OLIVA',1,1600.5,1,'true',1),(3,'PAN',1,10,0,'true',1);
    -- carta en departamento 2, venta en departamento 1: manda el documento
    INSERT INTO legacy__CartasTecnicas VALUES(10,438703,'ACEITE OLIVA',2,1,1),(11,99,'PAN',2,1,1);
    INSERT INTO legacy__CartasTecnicas_Detalle VALUES(10,2,1,2),(11,3,1,2);
    INSERT INTO legacy__Ventas VALUES(1,'08/11/26',1,'true'),(2,'08/23/26',1,'true'),(3,'13/08/26',2,'true'),(4,'2026-08-24',2,'false');
    INSERT INTO legacy__Ventas_Detalle VALUES(1,10,7,10),(2,10,2,10),(3,11,3,5),(4,11,9,5);
    INSERT INTO legacy__Recepciones VALUES(1,'08/11/26',1,'true');
    INSERT INTO legacy__Recepciones_Detalle VALUES(1,2,7,1600.5);
    ''')
    return c

def test_legacy_dates_mm_dd_first():
    assert _normalize_legacy_date('08/11/26') == '2026-08-11'
    assert _normalize_legacy_date('08/23/26') == '2026-08-23'
    assert _normalize_legacy_date('13/08/26') == '2026-08-13'
    assert _normalize_legacy_date('2026-08-11') == '2026-08-11'
    assert _normalize_legacy_date('') is None
    assert _normalize_legacy_date('sin fecha') is None

def test_sales_period_product_code_and_dates():
    c = db()
    rows = sales_period(c, department_id=1, code=2, date_from='2026-08-01', date_to='2026-08-31')
    assert len(rows) == 1 and rows[0]['Periodo'] == '2026-08' and rows[0]['Importe'] == 90
    assert sales_period(c, department_id=2, code=2) == []
    rows = sales_period(c, code=438703, date_from='2026-08-23', date_to='2026-08-23')
    assert len(rows) == 1 and rows[0]['Importe'] == 20
    assert sales_period(c, code=999999) == []

def test_top_detail_chart_dimensions():
    c = db()
    top = top_sales(c, department_id=1, code=2)
    assert len(top) == 1 and top[0]['Cantidad'] == 9 and top[0]['CodigosProducto'] == '2'
    assert top[0]['Departamento'] == 'PISO DE VENTA 1'
    det = sales_detail(c, department_id=1, code=2, date_from='2026-08-01', date_to='2026-08-11')
    assert len(det) == 1 and det[0]['Fecha'] == '2026-08-11'
    for group, kw in [('product', {'recipe_ids':[10]}), ('family', {'family_ids':['1']}),
                      ('department', {'department_ids':[1]})]:
        rows = sales_quantity_timeseries(c, group_by=group, date_from='2026-08-01', date_to='2026-08-11', **kw)
        assert rows and {r['Periodo'] for r in rows} == {'2026-08-11'}, (group, rows)
    rows = sales_quantity_timeseries(c, group_by='product', codes=[2])
    assert {r['Periodo'] for r in rows} == {'2026-08-23','2026-08-11'}

def test_inventory_no_duplicates_no_negative_zero():
    c = db()
    rows = inventory_value(c, department_id=1, code=2)
    assert len(rows) == 1 and rows[0]['stock'] == 7
    assert all(str(r['stock']) != '-0.0' and str(r['stock_value']) != '-0.0' for r in inventory_value(c))
    assert len(inventory_value(c)) == 4

def test_ui_help_css_grammar():
    html = pathlib.Path('space/static/index.html').read_text(encoding='utf-8') if pathlib.Path('space/static/index.html').exists() else pathlib.Path(__file__).resolve().parents[1].joinpath('static/index.html').read_text(encoding='utf-8')
    assert 'function helpHtml()' in html and "currentTable='__help'" in html
    assert 'Guía filtrada por' in html
    assert 'overflow-wrap:anywhere' in html
    assert 'settings-section-title h2' in html
    assert "totalRows===1?' registro'" in html
    assert 'no entran en los reportes por período' in html
    assert '>Volver</button>' not in html
