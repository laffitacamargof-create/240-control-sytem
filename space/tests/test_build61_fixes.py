"""Build61: extracciones filtradas, serie cero, Arqueo, token, etiquetas."""
import pathlib, sqlite3
from app.original_reports import sales_period, sales_quantity_timeseries

ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / 'static/index.html').read_text(encoding='utf-8')


def _db():
    c = sqlite3.connect(':memory:')
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE legacy__Departamentos(IdDpto,Departamento);
    CREATE TABLE legacy__Familias(IdFamilia,Familia);
    CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica,Codigo,Nombre,Departamento,Familia,IdFamilia);
    CREATE TABLE legacy__CartasTecnicas_Detalle(IdCartaTecnica,Codigo,Cantidad);
    CREATE TABLE legacy__Ventas(IdVenta,Fecha,Departamento,Inventariada);
    CREATE TABLE legacy__Ventas_Detalle(IdVenta,IdCartaTecnica,Cantidad,PVenta);
    CREATE TABLE legacy__Ventas_Extracciones(IdVenta,Cantidad);
    INSERT INTO legacy__Departamentos VALUES(1,'PISO'),(2,'ALMACEN');
    INSERT INTO legacy__Familias VALUES(1,'MERCADO'),(2,'ASEO');
    INSERT INTO legacy__CartasTecnicas VALUES(100,1,'AGUA',1,1,1),(200,10,'DESODORANTE',1,1,1);
    INSERT INTO legacy__CartasTecnicas_Detalle VALUES(100,10,1),(200,99,1);
    INSERT INTO legacy__Ventas VALUES(1,'08/23/26',1,'sí'),(2,'08/23/26',1,'sí');
    INSERT INTO legacy__Ventas_Detalle VALUES(1,100,10,100),(2,200,5,100);
    INSERT INTO legacy__Ventas_Extracciones VALUES(1,900),(2,700);
    """)
    return c


def test_extractions_not_mixed_into_code_filtered_sales():
    rows = sales_period(_db(), department_id=1, code=10)
    assert len(rows) == 1
    assert rows[0]['Importe'] == 1000
    assert rows[0]['Extracciones'] == 0
    assert rows[0]['TOTAL'] == 1000


def test_extractions_still_count_without_code_filter():
    rows = sales_period(_db(), department_id=1)
    assert rows[0]['Importe'] == 1500
    assert rows[0]['Extracciones'] == 1600
    assert rows[0]['TOTAL'] == -100


def test_selected_department_without_sales_is_zero_series():
    rows = sales_quantity_timeseries(_db(), group_by='department', department_ids=[1, 2])
    by_name = {}
    for row in rows:
        by_name[row['Serie']] = by_name.get(row['Serie'], 0) + row['Cantidad']
    assert by_name == {'PISO': 15, 'ALMACEN': 0}


def test_selected_family_and_product_without_sales_are_zero_series():
    rows = sales_quantity_timeseries(_db(), group_by='family', family_ids=['1', '2'])
    assert {row['Serie']: row['Cantidad'] for row in rows} == {'MERCADO': 15, 'ASEO': 0}
    rows = sales_quantity_timeseries(_db(), group_by='product', recipe_ids=[100, 999])
    assert {row['Serie']: row['Cantidad'] for row in rows} == {'1 · AGUA': 10, '999': 0}


def test_arqueo_token_labels_and_help_contracts():
    assert "currentModule.id==='arqueo-cup'" in HTML
    assert "[5000,'B5000CUP']" in HTML and 'TotalGeneralCUP' in HTML
    assert "TOTAL:'Importe − extracciones'" in HTML
    assert 'serie en cero, no desaparece' in HTML
    assert 'al filtrar por código quedan en cero' in HTML
    assert 'Total general CUP' in HTML
    # Revocar oculta el token y el mensaje no se duplica en dos estados.
    assert "$('cs240AiIssued').hidden=true;$('cs240AiToken').textContent=''" in HTML
    assert 'const status=(s,revoke=false)' in HTML
    assert "status('Autorización revocada." in HTML and ',true);' in HTML
