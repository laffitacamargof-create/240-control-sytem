"""Build59: código exacto, gráfica al cambiar dimensión, gramática, Salidas."""
import pathlib, sqlite3
from app.original_reports import sales_detail, top_sales
ROOT=pathlib.Path(__file__).resolve().parents[1]
HTML=(ROOT/'static/index.html').read_text(encoding='utf-8')

def _db():
    c=sqlite3.connect(':memory:'); c.row_factory=sqlite3.Row
    c.executescript("""
    CREATE TABLE legacy__Departamentos(IdDpto,Departamento);
    CREATE TABLE legacy__Familias(IdFamilia,Familia);
    CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica,Codigo,Nombre,Departamento,Familia,IdFamilia);
    CREATE TABLE legacy__CartasTecnicas_Detalle(IdCartaTecnica,Codigo,Cantidad);
    CREATE TABLE legacy__Ventas(IdVenta,Fecha,Departamento,Inventariada);
    CREATE TABLE legacy__Ventas_Detalle(IdVenta,IdCartaTecnica,Cantidad,PVenta);
    INSERT INTO legacy__Departamentos VALUES(1,'PISO');
    INSERT INTO legacy__Familias VALUES(1,'MERCADO');
    -- AGUA: carta 1, producto componente 10. DESODORANTE: carta 10.
    INSERT INTO legacy__CartasTecnicas VALUES(100,1,'AGUA',1,1,1),(200,10,'DESODORANTE',1,1,1),(300,438703,'CARTA SOLA',1,1,1);
    INSERT INTO legacy__CartasTecnicas_Detalle VALUES(100,10,1),(200,99,1),(300,77,1);
    INSERT INTO legacy__Ventas VALUES(1,'08/23/26',1,'sí');
    INSERT INTO legacy__Ventas_Detalle VALUES(1,100,408,100),(1,200,5,100),(1,300,7,100);
    """)
    return c

def test_code_10_is_product_not_other_recipe():
    rows=sales_detail(_db(),department_id=1,code=10)
    assert [r['Nombre'] for r in rows]==['AGUA']
    assert sum(r['Cantidad'] for r in rows)==408
    assert [r['Nombre'] for r in top_sales(_db(),code=10)]==['AGUA']

def test_recipe_code_still_works_when_no_product_has_it():
    rows=sales_detail(_db(),department_id=1,code=438703)
    assert [r['Nombre'] for r in rows]==['CARTA SOLA']

def test_chart_clears_and_grammar_and_salidas_help():
    assert 'clearSalesChartForDimension(config);' in HTML
    assert "selected:'seleccionada'" in HTML and "article:'una'" in HTML
    assert "config.plural+' '+config.selectedPlural" in HTML
    assert 'salida no inventariada' in HTML
    assert 'manda el producto y no se mezclan' in HTML
