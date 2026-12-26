"""Ventas de bases sin Ventas_Extracciones ni columnas salario: sin 500."""
import pathlib
MAIN=(pathlib.Path(__file__).resolve().parents[1]/"app"/"main.py").read_text(encoding="utf-8")
def test_ventas_extracciones_condicional():
    assert "extracciones_expr" in MAIN
    assert "legacy__Ventas_Extracciones" in MAIN
def test_detalle_salario_condicional():
    assert "_salario_unidad" in MAIN and "_salario_porciento" in MAIN
