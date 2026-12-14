"""Build57: totales, cuenta, submayor, carga DB, duplicados/formato."""
import pathlib, sqlite3
from app.original_reports import inventory_ledger, sales_detail
ROOT=pathlib.Path(__file__).resolve().parents[1]
HTML=(ROOT/'static/index.html').read_text(encoding='utf-8')
MAIN=(ROOT/'app/main.py').read_text(encoding='utf-8')

def _db():
    c=sqlite3.connect(':memory:'); c.row_factory=sqlite3.Row
    c.executescript('''
    CREATE TABLE legacy__Departamentos(IdDpto,Departamento);
    CREATE TABLE legacy__Familias(IdFamilia,Familia);
    CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica,Codigo,Nombre,Departamento,Familia,IdFamilia);
    CREATE TABLE legacy__Ventas(IdVenta,Fecha,Departamento,Inventariada);
    CREATE TABLE legacy__Ventas_Detalle(IdVenta,IdCartaTecnica,Cantidad,PVenta);
    CREATE TABLE legacy__Ventas_Detalle_Codigos(IdVenta,IdCartaTecnica,Codigo,Cantidad,Departamento);
    CREATE TABLE legacy__Recepciones(IdRecepcion,Fecha,Departamento,Inventariada);
    CREATE TABLE legacy__Recepciones_Detalle(IdRecepcion,Codigo,Cantidad,PCosto);
    INSERT INTO legacy__Departamentos VALUES(1,'PISO');
    INSERT INTO legacy__Familias VALUES(1,'MERCADO');
    INSERT INTO legacy__CartasTecnicas VALUES(10,1,'AGUA',1,1,1);
    INSERT INTO legacy__Ventas VALUES(1,'08/23/26',1,'sí');
    INSERT INTO legacy__Ventas_Detalle VALUES(1,10,2,100);
    INSERT INTO legacy__Ventas_Detalle_Codigos VALUES(1,10,10,3,'');
    INSERT INTO legacy__Recepciones VALUES(1,'08/11/26',1,'sí');
    INSERT INTO legacy__Recepciones_Detalle VALUES(1,10,10,50);
    ''')
    return c

def test_submayor_accepts_si_and_header_department_fallback():
    rows=inventory_ledger(_db(),10,1)
    assert [r['Tipo'] for r in rows]==['Recepción','Venta']
    assert rows[-1]['Saldo']==4  # 10 - 2*3

def test_sales_detail_has_no_duplicate_department_column():
    rows=sales_detail(_db())
    assert rows and rows[0]['Departamento']=='PISO'
    assert 'IdDepartamento' not in rows[0]

def test_totals_account_and_placeholder_contracts():
    assert '"totals": totals' in MAIN
    assert 'ventas-periodo-detallado' in MAIN and 'stock_value' in MAIN
    assert 'supabase_token' in MAIN and 'x-cs240-user-authorization' in MAIN
    assert 'const foot=totals' in HTML and "'TOTAL'" in HTML
    assert "departamentos:'Buscar departamento…'" in HTML
    assert "familias:'Buscar familia…'" in HTML
    assert 'fila <strong>TOTAL</strong>' in HTML
    assert 'minimumFractionDigits:2' in HTML
