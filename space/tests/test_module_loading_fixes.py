"""Regression tests: Build 21 module-loading hang (2026-12-14 total review).

Every module stayed on "Cargando…" with no error/timeout/retry, the title
stayed generic, Volver did not work while loading, Nomencladores showed
7 of 8 items, Ajustes exposed admin/editing controls in a read-only UI,
menus did not close each other and the summary said "1 opciones".
"""
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from app import main
from app.module_catalog import get_modules

INDEX = Path(__file__).resolve().parent.parent / "static" / "index.html"


def _html():
    return INDEX.read_text(encoding="utf-8")


def test_catalog_counts_and_eighth_nomenclador():
    groups = {g["name"]: [i["id"] for i in g["items"]] for g in get_modules()}
    assert len(groups["Nomencladores"]) == 8
    assert "usuarios" in groups["Nomencladores"]
    assert len(groups["Movimientos"]) == 10
    assert len(groups["Reportes"]) == 9
    assert groups["Caja"] == ["arqueo-cup"]
    assert len(groups["Ayuda"]) == 1


def test_module_detail_uses_table_names_without_counting_every_table(tmp_path, monkeypatch):
    db = tmp_path / "business.sqlite3"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE legacy__Productos(Codigo INTEGER)")
    con.execute("CREATE TABLE legacy__Usuarios(Id INTEGER)")
    con.commit(); con.close()
    monkeypatch.setattr(main, "DB_PATH", db)
    monkeypatch.setattr(main, "ACCESS_DB_PATH", tmp_path / "no-data.CAB")
    main._REQUEST_DB_PATH.set(None)
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    # Counting every legacy table on each module open was the slow path;
    # module_detail must not call the counting helper anymore.
    monkeypatch.setattr(main, "legacy_tables",
                        lambda: (_ for _ in ()).throw(AssertionError("counted")))
    client = TestClient(main.app)
    r = client.get("/api/modules/productos")
    assert r.status_code == 200
    assert r.json()["available_tables"] == ["Productos"]
    r = client.get("/api/modules/usuarios")
    assert r.status_code == 200
    assert r.json()["group"] == "Nomencladores"


def test_frontend_api_has_timeout_and_visible_retry():
    html = _html()
    assert "AbortController" in html
    assert "tardó demasiado" in html
    assert "Reintentar" in html


def test_frontend_immediate_title_and_home_cancels_loading():
    html = _html()
    assert "localItem?localItem.name" in html
    assert "function showHome(){" in html and "loadSeq++" in html


def test_frontend_menus_close_each_other_and_singular_option():
    html = _html()
    assert "details.menu" in html and "addEventListener('toggle'" in html
    assert "' opción'" in html and "' opciones'" in html


def test_settings_screen_has_admin_and_no_business_editing_controls():
    html = _html()
    settings = html.split('id="settingsScreen"', 1)[1].split("</section>\n<nav", 1)[0]
    # Franci (2027-01-01): conector de IA y sincronizador de escritorio
    # salen de Ajustes y se gestionan en el panel de control.
    assert "Abrir conector de IA" not in settings
    assert "Abrir sincronizador de escritorio" not in settings
    assert "Abrir panel de control" not in settings
    assert "Panel de control" not in settings
    assert 'id="cs240PcOpenAi"' in html and 'id="cs240PcOpenDesktop"' in html
    for label in ("Configurar sincronización", "Restablecer configuración",
                  "Borrar caja", "Importar clasificador"):
        assert label not in settings


def test_search_is_by_products_not_tables_or_families():
    html = _html()
    assert "Buscar por producto (código o nombre)" in html
    assert "Buscar en la tabla" not in html
    # Familia solo como dimensión de gráfica de Ventas (Franci 2026-12-14), no en búsqueda
    assert '<option value="familia">Familia</option>' in html
    assert "matchesProduct" in html
    assert '<option value="product" selected>Producto</option>' in html
