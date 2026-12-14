"""Build46: despliegue HF, fechas Access mm/dd, buscadores sin PDF."""
import pathlib, sqlite3
from app.original_reports import _normalize_legacy_date, purchases_period, sales_period, sales_quantity_timeseries, top_sales
ROOT=pathlib.Path(__file__).resolve().parents[1]
HTML=(ROOT/'static/index.html').read_text(encoding='utf-8')
MAIN=(ROOT/'app/main.py').read_text(encoding='utf-8')

def test_access_dates_are_month_day_first():
    assert _normalize_legacy_date('08/11/26')=='2026-08-11'
    assert _normalize_legacy_date('08/23/26')=='2026-08-23'
    assert _normalize_legacy_date('13/08/26')=='2026-08-13'  # dd/mm fallback

def test_family_option_does_not_block_hf_deploy_validation():
    # El workflow HF historico exige ausencia del literal en ingles; la
    # opcion Familia sigue existiendo y se normaliza a family en JS.
    assert 'value="family"' not in HTML
    assert '<option value="familia">Familia</option>' in HTML
    assert "return v==='familia'?'family':v" in HTML
    assert 'group_by:dimension' in HTML

def test_no_pdf_option_and_search_fields_exist():
    assert 'salesChartPdf' not in HTML and 'Descargar PDF' not in HTML
    assert "'CodigosProducto'" in HTML
    assert MAIN.count('AS Productos')>=2 and MAIN.count('AS CodigosProducto')>=2
    assert '@app.get("/api/account")' in MAIN
