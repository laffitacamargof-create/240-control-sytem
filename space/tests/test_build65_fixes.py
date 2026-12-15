"""Build65: blister alias search, mobile sticky first column, Ayuda."""
import pathlib, sqlite3
from app.main import _filter_report_rows, _multiword_match
from app.original_logic import _product_aliases

ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / 'static/index.html').read_text(encoding='utf-8')
MAIN = (ROOT / 'app/main.py').read_text(encoding='utf-8')

def _db():
    c = sqlite3.connect(':memory:')
    c.execute('CREATE TABLE legacy__CartasTecnicas(IdCartaTecnica,Codigo,Nombre)')
    c.execute('CREATE TABLE legacy__CartasTecnicas_Detalle(IdCartaTecnica,Codigo,Cantidad,Departamento)')
    c.execute("INSERT INTO legacy__CartasTecnicas VALUES(1,1,'AGUA MINERAL 500ML BLISTER'),(2,2,'CERVEZA CRISTAL CAJA')")
    c.execute('INSERT INTO legacy__CartasTecnicas_Detalle VALUES(1,10,12,1),(2,20,24,1)')
    return c

def test_alias_from_technical_card():
    aliases = _product_aliases(_db())
    assert aliases[10] == 'AGUA MINERAL 500ML BLISTER'
    # Productos: product name says SUELTA, alias finds BLISTER
    assert _multiword_match('AGUA 500 ML SUELTA 10 ' + aliases[10], 'blister agua')
    assert not _multiword_match('AGUA 500 ML SUELTA 10 ' + aliases[10], 'blister cerveza')

def test_alias_in_existencias_and_recepciones_rows():
    rows = [{'name':'AGUA 500 ML SUELTA','code':10,'aliases':'AGUA MINERAL 500ML BLISTER'},
            {'name':'CERVEZA SUELTA','code':20,'aliases':'CERVEZA CRISTAL CAJA'}]
    assert _filter_report_rows(rows, 'blister agua') == [rows[0]]
    docs = [{'Productos':'AGUA 500 ML SUELTA','CodigosProducto':'10','ProductosAlias':'AGUA MINERAL 500ML BLISTER'},
            {'Productos':'CERVEZA SUELTA','CodigosProducto':'20','ProductosAlias':'CERVEZA CRISTAL CAJA'}]
    assert _filter_report_rows(docs, 'blister agua') == [docs[0]]
    assert 'ProductosAlias' in MAIN and 'alias_expr' in MAIN
    assert "'aliases','ProductosAlias'" in HTML

def test_mobile_sticky_first_column_and_help():
    assert '.gridwrap table th:first-child,.gridwrap table td:first-child{position:sticky;left:0' in HTML
    assert 'la primera columna queda fija' in HTML
    assert 'también en Productos, Existencias y Recepciones' in HTML
    assert 'carta técnica o presentación' in HTML
