"""Build 26 total-review regressions (2026-12-14)."""
from pathlib import Path

from app import main

INDEX = Path(__file__).resolve().parent.parent / "static" / "index.html"
MAIN = Path(__file__).resolve().parent.parent / "app" / "main.py"


def _html():
    return INDEX.read_text(encoding="utf-8")


def test_ai_connector_visible_in_settings_and_revoke_verified():
    html = _html()
    assert "Conector de IA · Servicios externos MCP" in html
    assert "Abrir conector de IA" in html
    assert "#cs240DesktopLink,#cs240AiConnectLink" not in html
    assert "r.success!==true" in html
    assert "El servidor no confirmó la revocación" in html


def test_all_renderers_update_pager():
    html = _html()
    # renderTable + document/recipe/master/user/pos/product renderers
    assert html.count("updatePager();") >= 12
    assert "No hay productos.</div>';updatePager()" in html
    assert "No hay cartas técnicas.</div>';updatePager()" in html


def test_custom_interface_never_drops_usuarios():
    assert "item.id==='usuarios'" in _html()


def test_chart_no_families_all_selected_omits_ids_and_retry():
    html = _html()
    assert "departamentos, familias o productos" not in html
    assert "SALES_CHART_MAX_SERIES" in html
    assert 'onclick="loadSalesChart()">Reintentar' in html
    assert "$('salesChartSearch');if(s)s.value=''" in html


def test_product_search_exact_code_and_document_products():
    html = _html()
    assert "codes.some(v=>v===tokens[0])" in html
    assert "'Productos'" in html
    src = MAIN.read_text(encoding="utf-8")
    assert 'str(r["code"]).strip()==term if term.isdigit()' in src
    assert src.count("AS Productos") >= 1


def test_refresh_clears_search_and_status_wording():
    html = _html()
    assert "function refreshCurrent(){$('searchBox').value='';offset=0;" in html
    assert "base de datos restablecida" not in html
    assert "base de datos cargada" in html


def test_theme_applies_to_settings_screen():
    assert '.settings-screen{background:#101923' in _html()


def test_top_ventas_capped_and_stock_filters():
    src = MAIN.read_text(encoding="utf-8")
    # Cap applied after the search filter (Build 43): search first, then top 20.
    assert 'if report_type == "top-ventas":\n        result = result[:20]' in src
    html = _html()
    assert "currentTable='__stock';$('reportFilterBar').style.display='flex'" in html


def test_detail_title_spanish():
    html = _html()
    assert "sales:'Venta'" in html
    assert "receipts:'Recepción'" in html


def test_ai_scopes_read_only():
    src = MAIN.read_text(encoding="utf-8")
    assert '"read:dashboard", "read:catalog", "read:inventory", "read:sales"' in src
    assert "write:" not in src.split("allowed = {")[1].split("}")[0]
