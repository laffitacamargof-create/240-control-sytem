"""Pagina corporativa normal con enlaces a todas las aplicaciones."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
CORP = (ROOT / "static/corporativa.html").read_text(encoding="utf-8")
HTML = (ROOT / "static/index.html").read_text(encoding="utf-8")
SW = (ROOT / "static/sw.js").read_text(encoding="utf-8")


def test_enlaces_de_todas_las_aplicaciones():
    assert "https://laffitacamargof-create.github.io/240-control-sytem/" in CORP
    assert "releases/download/android-beta-v1.0.3/app-debug.apk" in CORP
    assert "Sincronizador de escritorio" in CORP
    assert "releases/tag/windows-web-beta-v1.0.0" in CORP
    assert "https://github.com/laffitacamargof-create/240-control-sytem/releases" in CORP


def test_corporativa_enlazada_desde_la_app_y_ayuda():
    assert 'href="./corporativa.html"' in HTML
    assert "Página corporativa y aplicaciones" in HTML
    assert "corporativa.html" in SW


def test_sin_pdf_y_con_candado():
    assert "Descargar PDF" not in CORP
    assert "icon.svg" in CORP


def test_explicacion_debajo_de_los_botones_y_botones_menores():
    assert "¿De qué trata la plataforma?" in CORP
    assert CORP.index("¿De qué trata la plataforma?") > CORP.rindex('class="btn')
    assert "padding:8px 12px" in CORP
