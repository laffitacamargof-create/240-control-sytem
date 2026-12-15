"""Build67: sticky column, detail modal, totals, chart caption, Spanish messages."""
import pathlib, sqlite3
ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / "static/index.html").read_text(encoding="utf-8")
MAIN = (ROOT / "app/main.py").read_text(encoding="utf-8")

def test_sticky_column_opaque_no_overlap():
    assert "background:Canvas" not in HTML
    assert ".gridwrap table tbody tr td:first-child" in HTML
    assert "border-collapse:separate;border-spacing:0" in HTML

def test_detail_modal_wide_not_truncated():
    assert ".editorbox.detail{width:min(980px,100%)}" in HTML
    assert "detail-table" in HTML and "width:max-content;min-width:100%" in HTML
    assert "classList.add('detail')" in HTML and "classList.remove('detail')" in HTML

def test_totals_recepciones_and_top():
    assert "AS Cantidad" in MAIN and "AS Importe" in MAIN
    assert '"top-ventas": ("Cantidad", "Importe")' in MAIN
    assert "'Cantidad','Importe','Inventariada'" in HTML
    assert "['ventas-periodo-detallado','top-ventas']" in HTML
    assert "Recepciones</strong>, <strong>Top ventas" in HTML  # Ayuda

def test_receipt_totals_math():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE d(IdRecepcion,Cantidad,PCosto)")
    c.executemany("INSERT INTO d VALUES(?,?,?)", [(1,10,202),(1,5,100),(2,3,50)])
    qty, imp = c.execute("SELECT SUM(Cantidad),SUM(Cantidad*PCosto) FROM d WHERE IdRecepcion=1").fetchone()
    assert (qty, imp) == (15, 2520)

def test_chart_caption_cleared_and_spanish_messages():
    assert "if(!all){const config=salesChartDimensionConfig" in HTML
    assert "spanishErrorMessage" in HTML
    assert "'Not Found':'No se encontró" in HTML
    assert "let msg='Error '" not in HTML
