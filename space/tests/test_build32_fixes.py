from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/'static/index.html').read_text(encoding='utf-8')
MAIN=(ROOT/'app/main.py').read_text(encoding='utf-8')
REPORTS=(ROOT/'app/original_reports.py').read_text(encoding='utf-8')
def test_revoke_inline_confirm():
    assert 'Confirmar revocación' in HTML
    assert "confirm('¿Revocar esta conexión de IA?" not in HTML
def test_usuarios_always_in_nomencladores():
    assert "nomGroup.items.push({id:'usuarios'" in HTML
def test_product_code_exact():
    assert 'str(r["code"]).strip()==term or int(term)==r["code"]' in MAIN
def test_receipts_include_product_names():
    assert 'GROUP_CONCAT(DISTINCT p.Nombre)' in MAIN and 'AS Productos' in MAIN
def test_top_sales_capped_20():
    assert 'if report_type == "top-ventas":\n        result = result[:20]' in MAIN
def test_submayor_spanish_headers():
    assert '"Saldo"' in REPORTS and '"Costo unitario"' in REPORTS and '"balance"' not in REPORTS
def test_dates_not_truncated():
    assert 'min-width:104px' in HTML and "padStart(2,'0')" in HTML
def test_chart_hidden_on_module_switch():
    assert "$('salesChartPanel').style.display='none';$('reportFilterBar')" in HTML
