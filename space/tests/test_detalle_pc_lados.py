from pathlib import Path
HTML=(Path(__file__).parents[1]/"static"/"index.html").read_text(encoding="utf-8")
def test_detalle_pc_scroll_horizontal_visible():
    assert "@media(min-width:761px)" in HTML
    assert ".detail-table{overflow-x:scroll;overflow-y:auto;max-height:52dvh}" in HTML
    assert ".detail-table::-webkit-scrollbar{width:14px;height:14px}" in HTML
def test_detalle_rueda_y_arrastre():
    assert "Shift+rueda" in HTML
    assert 'e.shiftKey?e.deltaY:0' in HTML
    assert 't.scrollLeft=sl-d' in HTML
def test_botones_intactos():
    assert HTML.count("<button")==69
