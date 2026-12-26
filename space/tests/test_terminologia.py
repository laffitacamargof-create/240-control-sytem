"""Terminología vigente (Franci, 2026-12-24).

Lo que antes se llamaba «cadena» ahora es «negocio» y lo que antes se
llamaba «negocio» ahora es «establecimiento del negocio». Aplica a todo
texto visible (interfaz, Ayuda, corporativa, sincronizador, panel,
Ajustes, mensajes); los identificadores internos (chain/business) y los
nombres propios históricos no cambian. Los botones son los mismos 69,
en la misma posición y con la misma función: solo cambia su texto.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATIC = ROOT / "space" / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
CADENA = re.compile(r"\bcadenas?\b", re.IGNORECASE)


def test_selector_y_boton_volver():
    assert "Seleccione el establecimiento del negocio" in HTML
    assert "Seleccione el negocio" not in HTML
    assert ">Volver a tu negocio</button>" in HTML
    assert "Volver a tu cadena" not in HTML
    assert "Quedarme en este establecimiento del negocio" in HTML


def test_sin_cadena_generica_visible():
    for nombre in ("index.html", "corporativa.html", "capacidades.html",
                   "conector-ia.html", "sincronizador.html"):
        texto = (STATIC / nombre).read_text(encoding="utf-8")
        visible = re.sub(r"<!--.*?-->", "", texto, flags=re.S)
        assert not CADENA.search(visible), nombre
    raiz = (ROOT / "index.html").read_text(encoding="utf-8")
    assert not CADENA.search(raiz)


def test_ayuda_ajustes_y_panel():
    assert "Administrador de cuentas, negocios y establecimientos del negocio" in HTML
    assert "Guardar nombre de negocio" in HTML
    assert "Guardar nombre de establecimiento del negocio" in HTML
    assert "Cambiar contraseña del negocio" in HTML
    assert "escoges el establecimiento del negocio" in HTML
    assert "como si fuera un negocio" in HTML
    assert "Crear negocio" in HTML
    assert "Crear establecimiento del negocio" in HTML
    assert "Restablecer contraseña de negocio" in HTML


def test_botones_mismo_inventario():
    assert len(re.findall(r"<button\b", HTML, re.IGNORECASE)) == 69


def test_mensajes_del_servidor():
    main = (ROOT / "space" / "app" / "main.py").read_text(encoding="utf-8")
    assert "Seleccione un establecimiento del negocio para continuar." in main
    assert not CADENA.search(main)


def test_sincronizador_textos_visibles():
    onboarding = ROOT / "desktop_sync" / "onboarding.py"
    if onboarding.exists():
        texto = onboarding.read_text(encoding="utf-8")
        assert "Pantalla 2 de 3 · Crear establecimiento del negocio" in texto
        assert "Pantalla 3 de 3 · Negocio" in texto
        assert '"Buscar negocio"' in texto
        assert not CADENA.search(texto)


def test_android_asset_identico_a_web():
    assets = ROOT / "android" / "app" / "src" / "main" / "assets"
    if assets.exists():
        for nombre in ("index.html", "corporativa.html", "capacidades.html",
                       "conector-ia.html", "sincronizador.html"):
            assert (assets / nombre).read_text(encoding="utf-8") == \
                (STATIC / nombre).read_text(encoding="utf-8"), nombre
