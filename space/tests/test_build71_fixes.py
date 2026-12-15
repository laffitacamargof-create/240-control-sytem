"""Build 71: centavo de redondeo, formato de detalle y placeholder Arqueo."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / "static/index.html").read_text(encoding="utf-8")

def test_total_dinero_redondea_a_centavos():
    # El TOTAL de Ventas (40868228.8552) debe mostrar ,86 como el panel,
    # no ,85 por la representacion binaria al formatear.
    assert "Math.round((n+Number.EPSILON)*100)/100" in HTML

def test_detalle_formatea_dinero_como_texto():
    # TotalEfectivo llega como texto "1358000.0000": debe salir formateado.
    assert "efectivo|transferencia|devuelt|consignacion|pagado|usd|cup" in HTML
    assert "(moneyCol&&/^-?\\d+(\\.\\d+)?$/.test(String(v).trim()))" in HTML

def test_placeholder_arqueo_por_venta():
    assert "'arqueo-cup':'Buscar por venta (número)…'" in HTML
