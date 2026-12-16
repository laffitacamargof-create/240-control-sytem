"""Regresión: sin botón Aplicaciones y botones originales en la barra."""
from pathlib import Path
import re

STATIC = Path(__file__).resolve().parents[1] / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
SW = (STATIC / "sw.js").read_text(encoding="utf-8")


def test_sin_boton_aplicaciones():
    assert ">Aplicaciones<" not in HTML
    assert 'href="./corporativa.html"' not in HTML


def test_botones_originales_en_orden():
    barra = re.search(r'<div class="toolbar">(.*?)</div>', HTML, re.S).group(1)
    esperado = [
        "openGroup('Movimientos',event)\">Movimientos",
        "openGroup('Reportes',event)\">Reportes",
        "openModule('existencias')\">Existencias",
        "openModule('punto-venta')\">Punto de venta",
        "openModule('recepciones')\">Recepciones",
        "openModule('transferencias')\">Transferencias",
        "openModule('ventas')\">Ventas",
        "openModule('salidas')\">Salidas",
        "refreshCurrent()\">Actualizar",
    ]
    posiciones = [barra.index(e) for e in esperado]
    assert posiciones == sorted(posiciones)


def test_open_group_definida_y_apunta_a_grupos():
    assert "function openGroup(name,event)" in HTML
    assert 'data-group="Movimientos"' in HTML
    assert 'data-group="Reportes"' in HTML


def test_todos_los_handlers_definidos():
    definidos = set(re.findall(r"(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(", HTML))
    usados = set(re.findall(r'on\w+="([A-Za-z_$][\w$]*)\(', HTML)) - {"if"}
    assert usados <= definidos, usados - definidos


def test_cache_actualizada():
    assert "v45" in SW
