"""Interfaz personalizada por establecimiento del negocio: funciones ficticias sin backend.

La configuración del establecimiento del negocio (custom_fields) puede traer listados,
notificaciones y tarjetas propios; el frontend los renderiza igual en
web y móvil, sin cambiar la lógica del servidor. Sin configuración
personalizada se usa la interfaz estándar.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML = (ROOT / "space/static/index.html").read_text("utf-8")


def test_panel_personalizado_existe():
    assert 'id="customInterfacePanel"' in HTML
    assert "function renderCustomInterface(config)" in HTML
    assert "renderCustomInterface(config)" in HTML


def test_funciones_ficticias_listado_notificacion_tarjeta():
    assert "f.type==='listado'" in HTML
    assert "f.type==='notificacion'" in HTML
    assert "f.type==='tarjeta'" in HTML
    assert "config.custom_fields" in HTML


def test_sin_personalizada_se_usa_estandar():
    assert "clearCustomInterface()" in HTML
    assert "ui.mode==='custom'" in HTML


def test_contenido_personalizado_se_escapa():
    # Todo texto de la configuración pasa por esc(): sin HTML inyectado.
    bloque = HTML.split("function renderCustomInterface")[1].split("function clearCustomInterface")[0]
    assert "esc(clean(" in bloque
    assert "innerHTML=html" in bloque


def test_ayuda_explica_interfaz_personalizada():
    assert "interfaz personalizada" in HTML
    assert "sin reinstalar" in HTML
