import pathlib
HTML=(pathlib.Path(__file__).resolve().parents[1]/"static"/"index.html").read_text()
def test_movil_sin_columna_fija_ni_derrame():
    assert "20261225-tablas-movil-sin-sobreponer" in HTML
    assert ".gridwrap table th:first-child,.gridwrap table td:first-child,.detail-table th:first-child,.detail-table td:first-child{position:static" in HTML
    assert "overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:220px" in HTML
    assert "la primera columna queda fija" not in HTML
def test_detalle_pc_lados_intacto():
    assert ".detail-table{overflow-x:scroll;overflow-y:auto;max-height:52dvh}" in HTML
    assert "Shift+rueda" in HTML or "shiftKey" in HTML
