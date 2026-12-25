"""Distribución móvil vertical estilo app empresarial (solo presentación)."""
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
SW = (STATIC / "sw.js").read_text(encoding="utf-8")


def test_bloque_movil_presente():
    assert 'id="cs240-mobile-layout"' in HTML
    assert "@media(max-width:760px)" in HTML


def test_navegacion_inferior_dos_grupos_sin_repetidos():
    assert ".menubar{position:fixed" in HTML
    assert "grid-template-columns:repeat(2,minmax(0,1fr))" in HTML
    assert "env(safe-area-inset-bottom)" in HTML
    for grupo in ("Nomencladores", "Movimientos", "Reportes", "Caja", "Ayuda"):
        assert grupo in HTML


def test_tabla_protagonista_pantalla_completa():
    assert "#modulePanel{height:calc(100dvh" in HTML
    assert "#modulePanel .gridwrap{flex:1 1 auto" in HTML
    assert ".gridwrap table{min-width:100%}" in HTML


def test_kpi_importe_ancho_completo_y_tactil():
    assert ".card:nth-child(3){grid-column:1/-1" in HTML
    assert "min-height:48px" in HTML  # objetivos táctiles
    assert "font-size:16px" in HTML  # sin zoom al enfocar campos


def test_ayuda_y_cache_actualizadas():
    assert "<h3>En el teléfono</h3>" in HTML
    assert "v54" in SW


def test_ninguna_funcion_se_quita():
    for texto in ("Volver a tu negocio", "Cerrar sesión", "Movimientos",
                  "Reportes", "Existencias", "Ajustes", "Punto de venta",
                  "Mostrar gráfica"):
        assert texto in HTML
    assert "Descargar PDF" not in HTML

def test_horizontal_riel_lateral():
    assert "@media(orientation:landscape) and (max-height:540px)" in HTML
    assert ".menubar{position:fixed;left:0;top:0;bottom:0" in HTML
    assert "riel lateral" in HTML
