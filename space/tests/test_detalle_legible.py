from pathlib import Path
HTML=(Path(__file__).resolve().parents[1]/"static"/"index.html").read_text(encoding="utf-8")
def test_detalle_legible():
    assert "20261225-detalle-legible" in HTML
    assert "priority=['Nombre','Producto'" in HTML
    assert "'Cantidad','Importe'" in HTML
    assert "cantidad|importe|extraccion|extracciones|total|valor" in HTML
    assert "precio|pventa|pcosto" not in HTML.split("const totals={}")[1].split("}")[0]
    assert "if(k==='extractions')continue" in HTML
    assert "k==='Departamento'&&header.DepartamentoNombre" in HTML
    assert HTML.count("<button")==69
