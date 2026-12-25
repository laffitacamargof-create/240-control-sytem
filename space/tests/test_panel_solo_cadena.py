from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML = (ROOT / "space/static/index.html").read_text(encoding="utf-8")
MAIN = (ROOT / "space/app/main.py").read_text(encoding="utf-8")


def test_panel_solo_como_cadena_fuera_de_ajustes():
    settings = HTML.split('id="settingsScreen"', 1)[1].split("</section>\n<nav", 1)[0]
    assert "Abrir panel de control" not in HTML
    assert "Panel de control" not in settings
    assert "cs240PlatformLauncher" not in settings
    # El lanzador interno permanece oculto: solo lo dispara el acceso como negocio.
    assert "#cs240DesktopLink,#cs240PlatformLauncher{display:none!important}" in HTML
    assert "data.mode==='panel_control'" in HTML
    assert "document.getElementById('cs240PlatformLauncher').click()" in HTML
    assert '_normalized_panel_username(credentials.username) == "panel de control"' in MAIN
    assert '"mode": "panel_control"' in MAIN
    assert "se abre solo entrando en la pantalla de acceso como si fuera un negocio" in HTML
    assert "no está en Ajustes" in HTML


def test_asset_android_identico_si_existe():
    asset = ROOT / "android/app/src/main/assets/index.html"
    if asset.exists():
        assert asset.read_bytes() == (ROOT / "space/static/index.html").read_bytes()
