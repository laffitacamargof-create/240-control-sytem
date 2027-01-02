"""Pagina corporativa: introduccion primero, botones pequenos, detalle y mas paginas."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"
CORP = (STATIC / "corporativa.html").read_text(encoding="utf-8")
CAP = (STATIC / "capacidades.html").read_text(encoding="utf-8")
IA = (STATIC / "conector-ia.html").read_text(encoding="utf-8")
SYNC = (STATIC / "sincronizador.html").read_text(encoding="utf-8")
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
SW = (STATIC / "sw.js").read_text(encoding="utf-8")


def test_enlaces_de_todas_las_aplicaciones():
    assert "https://laffitacamargof-create.github.io/240-control-sytem/" in CORP
    assert "releases/download/android-beta-v1.3.6/app-debug.apk" in CORP
    assert "Sincronizador de escritorio" in CORP
    assert "releases/download/windows-web-beta-v1.0.0/240.Control.System.Setup.1.0.0.exe" in CORP  # consulta Windows restaurada por orden de Franci 2027-01-02
    assert "Consulta en la computadora" not in CORP
    assert "releases/download/desktop-v0.3.8/ControlSystem240-Setup.exe" in CORP
    assert "releases/download/desktop-v0.3.8/SHA256SUMS.txt" in CORP
    assert "https://github.com/laffitacamargof-create/240-control-sytem/releases\"" not in CORP
    assert "releases/tag/" not in CORP
    assert "releases/download/desktop-v0.3.8/ControlSystem240-Setup.exe" in SYNC
    assert "https://github.com/laffitacamargof-create/240-control-sytem/releases\"" not in SYNC


def test_corporativa_en_ayuda_sin_boton_aplicaciones():
    assert 'href="./corporativa.html"' not in HTML
    assert ">Aplicaciones<" not in HTML
    assert "Página corporativa y aplicaciones" in HTML
    assert "capacidades" in HTML and "conector de IA" in HTML
    for pagina in ("corporativa.html", "capacidades.html", "conector-ia.html", "sincronizador.html"):
        assert pagina in SW


def test_sin_pdf_y_con_candado():
    for pagina in (CORP, CAP, IA, SYNC):
        assert "Descargar PDF" not in pagina
        assert "icon.svg" in pagina
        assert "240 Control System" in pagina


def test_introduccion_primero_botones_pequenos_y_detalle_debajo():
    # La introduccion a la plataforma va antes que cualquier boton.
    assert "plataforma de gestión comercial de solo consulta" in CORP
    assert CORP.index("plataforma de gestión comercial de solo consulta") < CORP.index('class="btn')
    assert CORP.index("conector de IA") < CORP.index('class="btn')
    # Botones pequenos, con todas las opciones.
    assert "padding:7px 11px" in CORP
    # Debajo de los botones, el detalle de capacidades con enlaces a mas paginas.
    assert "Capacidades en detalle" in CORP
    assert CORP.index("Capacidades en detalle") > CORP.index('class="btn')
    for enlace in ('href="./capacidades.html"', 'href="./conector-ia.html"', 'href="./sincronizador.html"'):
        assert enlace in CORP
        assert CORP.index(enlace) > CORP.index("Capacidades en detalle")


def test_paginas_de_detalle():
    assert "Nomencladores" in CAP and "Movimientos" in CAP and "Reportes" in CAP
    assert "Gráficas dentro de Ventas" in CAP
    assert "por producto" in CAP and "familia" in CAP and "departamento" in CAP
    assert "MCP" in IA and "sin caducidad" in IA and "solo consulta" in IA
    assert "7, 30, 60" in IA and "90" in IA
    assert "licencia general" in SYNC and "negocio" in SYNC and "establecimiento del negocio" in SYNC and "cadena" not in SYNC.lower() and "automáticamente" in SYNC
    for pagina in (CAP, IA, SYNC):
        assert 'href="./corporativa.html"' in pagina
