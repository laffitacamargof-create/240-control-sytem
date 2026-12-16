"""Build69: Arqueo labels, detail modal, Ventas/Salidas totals, format, messages."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / "static/index.html").read_text(encoding="utf-8")
MAIN = (ROOT / "app/main.py").read_text(encoding="utf-8")

def test_arqueo_column_labels_and_format():
    assert "B5000CUP:'Billetes 5.000 CUP'" in HTML
    assert "TC:'Tasa de cambio'" in HTML
    assert "entero=/^(lineas|documentos|ventas|usdcantidad|mlccantidad|id|b\\d+cup|printer)/i" in HTML

def test_detail_modal_sticky_totals_cerrar():
    assert ".detail-table th:first-child,.detail-table td:first-child{position:sticky" in HTML
    assert "dfoot" in HTML and "cancelBtn.textContent='Cerrar'" in HTML

def test_totales_ventas_salidas():
    assert "Extracciones:rows.reduce" in HTML and "TOTAL:rows.reduce" in HTML
    assert "'Lineas','Cantidad','Importe','Inventariada'" in HTML
    assert "AS Cantidad" in MAIN and "AS Importe" in MAIN
    assert "<strong>Ventas, Recepciones, Salidas" in HTML  # Ayuda

def test_mensajes_espanol():
    assert "Completa este campo." in HTML
    assert "spanishErrorMessage" in HTML
