"""Build63: desktop revoke, multiword search, mobile table, chart dates."""
import pathlib, sqlite3
from app.main import _multiword_match, _filter_report_rows, _like_token_params

ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / 'static/index.html').read_text(encoding='utf-8')
MAIN = (ROOT / 'app/main.py').read_text(encoding='utf-8')

def test_multiword_product_search_any_order_accents():
    assert _multiword_match('AGUA MINERAL 500ML BLISTER', 'blister agua')
    assert _multiword_match('CERVEZA CRISTAL CAJA', 'caja cristal')
    assert _multiword_match('LIMÓN REFRESCO', 'limon refresco')
    assert not _multiword_match('AGUA MINERAL', 'agua cerveza')
    rows=[{'Producto':'AGUA MINERAL 500ML BLISTER','CodigosProducto':'10'},
          {'Producto':'DESODORANTE','CodigosProducto':'99'}]
    assert _filter_report_rows(rows,'blister agua')==[rows[0]]
    assert _filter_report_rows(rows,'10')==[rows[0]]

def test_like_token_params_and_semantics():
    fragment,params=_like_token_params(['Nombre','Codigo'],'blister agua')
    assert fragment.count(' AND ')==1 and len(params)==4
    c=sqlite3.connect(':memory:'); c.execute('CREATE TABLE t(Nombre,Codigo)')
    c.executemany('INSERT INTO t VALUES(?,?)',[('AGUA BLISTER','10'),('AGUA SUELTA','11')])
    rows=c.execute(f'SELECT Nombre FROM t WHERE {fragment}',params).fetchall()
    assert rows==[('AGUA BLISTER',)]

def test_desktop_revoke_two_step_feedback_token_disappears():
    assert "confirm('¿Revocar este token" not in HTML
    assert 'Confirmar revocación' in HTML
    assert 'cs240DesktopRevokeHint' in HTML
    assert "Token del sincronizador revocado: ya no funciona y desapareció de la pantalla." in HTML
    assert "$('cs240DesktopToken').textContent='';$('cs240DesktopResult').hidden=true" in HTML
    assert 'result.success===false' in HTML
    assert 'cs240_revoke_desktop_sync_token' in MAIN and '"success": True' in MAIN

def test_mobile_table_scroll_and_chart_date_labels():
    assert '.gridwrap{overflow-x:auto' in HTML and '-webkit-overflow-scrolling:touch' in HTML
    assert 'table{width:max-content;min-width:100%;white-space:nowrap}' in HTML
    assert 'formatChartDate' in HTML and "m[3]+'/'+m[2]+'/'+m[1]" in HTML
    assert 'Fecha (día/mes/año)' in HTML
    assert 'blister agua' in HTML  # Ayuda
    assert 'desliza la tabla hacia los lados' in HTML
