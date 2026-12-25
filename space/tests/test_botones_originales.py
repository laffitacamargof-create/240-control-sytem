"""Regresión: botones originales; Nomencladores, Movimientos, Reportes y Caja abajo; autoactualización 30 s."""
from pathlib import Path
import re

STATIC = Path(__file__).resolve().parents[1] / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
SW = (STATIC / "sw.js").read_text(encoding="utf-8")


def test_sin_boton_aplicaciones():
    assert ">Aplicaciones<" not in HTML
    assert 'href="./corporativa.html"' not in HTML


def test_botones_originales_en_orden():
    # Arriba quedan solo los accesos directos de siempre, en su orden.
    barra = re.search(r'<div class="toolbar">(.*?)</div>\n<main', HTML, re.S).group(1)
    esperado = [
        "openModule('existencias')\">Existencias",
        "openModule('punto-venta')\">Punto de venta",
        "openModule('recepciones')\">Recepciones",
        "openModule('transferencias')\">Transferencias",
        "openModule('ventas')\">Ventas",
        "openModule('salidas')\">Salidas",
    ]
    posiciones = [barra.index(e) for e in esperado]
    assert posiciones == sorted(posiciones)


def test_open_group_definida_y_apunta_a_grupos():
    assert "function openGroup(name,event)" in HTML
    assert 'data-group="Movimientos"' in HTML
    assert 'data-group="Reportes"' in HTML
    assert 'data-group="Caja"' in HTML


def test_todos_los_handlers_definidos():
    definidos = set(re.findall(r"(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(", HTML))
    usados = set(re.findall(r'on\w+="([A-Za-z_$][\w$]*)\(', HTML)) - {"if"}
    assert usados <= definidos, usados - definidos


def test_cache_actualizada():
    assert "v55" in SW


def test_sin_boton_actualizar_y_autoactualizacion_30_segundos():
    assert 'onclick="refreshCurrent()">Actualizar' not in HTML
    assert "const AUTO_REFRESH_MS=30000;" in HTML
    assert "autoRefreshTimer=setInterval(autoRefreshCurrent,AUTO_REFRESH_MS);" in HTML
    assert "autoRestoreTimer=setInterval(checkAutomaticRestore,AUTO_REFRESH_MS);" in HTML
    assert "startAutoRefresh();" in HTML
    assert "30 segundos" in HTML


def test_autoactualizacion_no_interrumpe_ni_borra_estado():
    assert "function autoRefreshBlocked()" in HTML
    assert "['INPUT','SELECT','TEXTAREA'].includes(active.tagName)" in HTML
    assert "async function refreshViewPreservingState()" in HTML
    bloque = HTML.split("async function refreshViewPreservingState()", 1)[1].split("async function autoRefreshCurrent()", 1)[0]
    assert "$('searchBox').value=''" not in bloque
    assert "offset=0" not in bloque
    assert "reportFilters={}" not in bloque


def test_movimientos_caja_reportes_solo_abajo_sin_repetidos():
    # Orden de Franci: Nomencladores, Movimientos, Reportes y Caja abajo; quita arriba,
    # nada más (Nomencladores sigue abajo y los demás accesos, arriba).
    menubar = re.search(r'<nav class="menubar" id="menubar">(.*?)</nav>', HTML, re.S).group(1)
    barra = re.search(r'<div class="toolbar">(.*?)</div>\n<main', HTML, re.S).group(1)
    grupos = re.findall(r"<summary>([^<]+)</summary>", menubar)
    assert grupos == ["Nomencladores", "Movimientos", "Reportes", "Caja"]
    for nombre in ("Movimientos", "Caja", "Reportes"):
        assert nombre not in barra
        assert HTML.count(f'data-group="{nombre}"') == 1
        assert HTML.count(f"<summary>{nombre}</summary>") == 1
    assert "grid-template-columns:repeat(4,minmax(0,1fr))" in HTML


def test_ayuda_arriba_junto_cerrar_sesion_sin_repetirse_abajo():
    header = re.search(r'<header class="titlebar">(.*?)</header>', HTML, re.S).group(1)
    menubar = re.search(r'<nav class="menubar" id="menubar">(.*?)</nav>', HTML, re.S).group(1)
    assert 'id="helpButton"' in header
    assert header.index('id="helpButton"') < header.index('id="logoutButton"')
    assert "Ayuda" not in menubar
    assert HTML.count('id="helpButton"') == 1
    assert HTML.count('data-group="Ayuda"') == 1
    # Mismo color azul arriba que Ajustes/Volver a tu negocio.
    assert ".titlebar .titlebar-menu>summary{" in HTML
    ayuda_css = HTML.split(".titlebar .titlebar-menu>summary{", 1)[1].split("}", 1)[0]
    assert "color:#fff" in ayuda_css
    assert "background:#ffffff18" in ayuda_css
    assert "border:1px solid #ffffff55" in ayuda_css
