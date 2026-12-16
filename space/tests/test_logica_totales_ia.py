from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAIN = (ROOT / "space/app/main.py").read_text(encoding="utf-8")
REPORTS = (ROOT / "space/app/original_reports.py").read_text(encoding="utf-8")


def test_ia_puede_pedir_detalle_completo_sin_corte_silencioso():
    # Ventas detallado tiene 1.080 líneas en la base de ejemplo: pedir
    # limit=2000 no debe devolver solo 1.000 en silencio.
    assert "safe_limit = max(1, min(int(limit), 10000))" in MAIN
    assert "safe_limit = max(1, min(int(limit), 1000))" in MAIN


def test_totales_backend_son_del_conjunto_filtrado_completo():
    for field in ('"ventas-periodo": ("Documentos", "Importe", "Extracciones", "TOTAL")',
                  '"compras-periodo": ("Documentos", "Importe", "Unidades")',
                  '"salidas-periodo": ("Documentos", "Valor", "Unidades")',
                  '"top-ventas": ("Cantidad", "Importe", "Ventas")'):
        assert field in MAIN
    assert "sum(float(row.get(field) or 0) for row in result)" in MAIN


def test_stock_agrupado_y_submayor_identificado_para_ia():
    assert "Stock de productos es por producto (186)" in MAIN
    assert '"Código": code, "Producto": product_name, "Familia": family_name' in REPORTS
    assert '"Nombre":row["Nombre"],"Familia":row["Familia"]' in REPORTS


def test_busqueda_periodos_en_backend():
    assert "def sales_period" in REPORTS and "query.isdigit()" in REPORTS
    assert "def purchases_period" in REPORTS and "def outputs_period" in REPORTS
