from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/'static/index.html').read_text(encoding='utf-8')
CATALOG=(ROOT/'app/module_catalog.py').read_text(encoding='utf-8')
MAIN=(ROOT/'app/main.py').read_text(encoding='utf-8')

def test_charts_inside_ventas_not_separate_tab():
    assert '>Gráficas</button>' not in HTML
    assert 'id="salesChartPanel"' in HTML
    assert "id==='ventas'" in HTML and "$('salesChartPanel').style.display='block'" in HTML
    assert 'Las gráficas están dentro de Ventas' in HTML

def test_chart_filters_product_family_department():
    for value in ('value="product"','value="familia"','value="department"'):
        assert value in HTML
    assert "endpoint:'original/families',parameter:'family_ids',label:'Familia'" in HTML
    assert "endpoint:'original/departments',parameter:'department_ids'" in HTML
    assert "parameter:'recipe_ids'" in HTML
    assert 'group_by:dimension' in HTML
    assert 'family_ids' in MAIN  # backend series accepts family filter

def test_chart_not_all_at_once_by_default():
    assert 'id="salesChartSelectAll"' not in HTML
    assert 'Seleccionar todos' not in HTML
    assert "value=\"'+chartEscape(item.id)+'\" checked" not in HTML
    assert 'if(items.length)loadSalesChart();' not in HTML
    assert 'No se muestra todo de golpe' in HTML
    assert 'SALES_CHART_MAX_SERIES=12' in HTML
    # explicit Mostrar gráfica; checking a box only updates the info line
    assert "$('salesChartRefresh')?.addEventListener('click',loadSalesChart)" in HTML
    assert "$('salesChartChoices')?.addEventListener('change',updateSalesChartSelectionInfo)" in HTML
    # selected ids always sent as filter
    assert 'selected.forEach(value=>params.append(config.parameter,value))' in HTML

def test_help_explains_everything():
    assert '"name":"Guía de uso del sistema"' in CATALOG
    for text in ('Ayuda · Guía de uso','solo consulta','data.CAB','sincronizador',
                 'Panel principal','Buscar y paginar','Nomencladores','Movimientos',
                 'Ventas y sus gráficas','dentro de Ventas','Producto</strong>, <strong>Familia</strong> o <strong>Departamento',
                 'Reportes','Arqueo CUP','Conector de IA','sin caducidad','Revocar',
                 'Si se cae la conexión','última actualización','Problemas frecuentes'):
        assert text in HTML, text
