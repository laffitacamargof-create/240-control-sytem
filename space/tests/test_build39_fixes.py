"""Build 39 regression: combined report filters, legacy dates, chart series."""
import sqlite3
from app.original_reports import (sales_period, purchases_period, top_sales,
    sales_detail, sales_quantity_timeseries, inventory_ledger, _normalize_legacy_date)

def db():
    c = sqlite3.connect(':memory:'); c.row_factory = sqlite3.Row
    c.executescript('''
    CREATE TABLE legacy__Departamentos(IdDpto,Departamento);
    CREATE TABLE legacy__Familias(IdFamilia,Familia);
    CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica,Codigo,Nombre,Departamento,Familia,IdFamilia);
    CREATE TABLE legacy__Ventas(IdVenta,Fecha,Departamento,Inventariada);
    CREATE TABLE legacy__Ventas_Detalle(IdVenta,IdCartaTecnica,Cantidad,PVenta);
    CREATE TABLE legacy__Ventas_Extracciones(IdVenta,Cantidad);
    CREATE TABLE legacy__Recepciones(IdRecepcion,Fecha,Departamento,Inventariada);
    CREATE TABLE legacy__Recepciones_Detalle(IdRecepcion,Codigo,Cantidad,PCosto);
    INSERT INTO legacy__Departamentos VALUES(1,'ALMACEN'),(2,'COCINA');
    INSERT INTO legacy__Familias VALUES(1,'ACEITES');
    INSERT INTO legacy__CartasTecnicas VALUES(10,438703,'ACEITE OLIVA',1,1,1),(11,99,'PAN',2,1,1);
    INSERT INTO legacy__Ventas VALUES(1,'08/23/26',1,'true'),(2,'2026-08-24',2,'true'),(3,'2026-09-01',1,'true');
    INSERT INTO legacy__Ventas_Detalle VALUES(1,10,2,10),(2,11,3,5),(3,10,4,10);
    INSERT INTO legacy__Recepciones VALUES(1,'08/23/26',1,'true');
    INSERT INTO legacy__Recepciones_Detalle VALUES(1,2,5,100);
    ''')
    return c

def test_legacy_dates():
    assert _normalize_legacy_date('08/23/26') == '2026-08-23'
    assert _normalize_legacy_date('2026-08-23') == '2026-08-23'

def test_sales_period_combined_filters():
    c = db()
    rows = sales_period(c, department_id=1, code=438703, date_from='2026-08-01', date_to='2026-08-31')
    assert len(rows) == 1 and rows[0]['Periodo'] == '2026-08' and rows[0]['Importe'] == 20
    assert sales_period(c, department_id=2, code=438703) == []
    assert len(sales_period(c, date_from='2026-09-01')) == 1

def test_purchases_and_detail_dates():
    c = db()
    assert purchases_period(c, department_id=1, code=2, date_from='2026-08-01')[0]['Unidades'] == 5
    assert purchases_period(c, department_id=1, code=2, date_from='2026-09-01') == []
    rows = sales_detail(c, department_id=1, code=438703, date_from='2026-08-01', date_to='2026-08-31')
    assert len(rows) == 1 and rows[0]['Fecha'] == '2026-08-23'
    assert sales_detail(c, department_id=1, code=99) == []

def test_top_and_chart_all_dimensions():
    c = db()
    top = top_sales(c, limit=20, department_id=1, code=438703, date_from='2026-08-01', date_to='2026-08-31')
    assert len(top) == 1 and top[0]['Cantidad'] == 2
    for group, kw in [('product', {'recipe_ids':[10]}), ('family', {'family_ids':['1']}), ('department', {'department_ids':[1]})]:
        rows = sales_quantity_timeseries(c, group_by=group, **kw)
        assert rows, group
        expected = {'2026-08-23','2026-08-24','2026-09-01'} if group=='family' else {'2026-08-23','2026-09-01'}
        assert {r['Periodo'] for r in rows} == expected, (group, rows)
    rows = sales_quantity_timeseries(c, group_by='product', recipe_ids=[10], date_from='2026-09-01')
    assert len(rows) == 1 and rows[0]['Serie'] == '438703 · ACEITE OLIVA'
