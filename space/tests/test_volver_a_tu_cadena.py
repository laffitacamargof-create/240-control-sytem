"""Volver a tu negocio: cambiar de establecimiento del negocio sin contraseña (web y móvil)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML = (ROOT / "space/static/index.html").read_text("utf-8")


def test_boton_junto_a_cerrar_sesion():
    assert 'id="chainButton"' in HTML
    assert ">Volver a tu negocio</button>" in HTML
    assert HTML.index('id="chainButton"') < HTML.index('id="logoutButton"')


def test_volver_no_pide_contrasena():
    bloque = HTML.split("async function backToChain()")[1].split("function closeBusinessPicker")[0]
    assert "auth/businesses" in bloque
    assert "password" not in bloque.lower()
    assert "loginPassword" not in bloque


def test_cambiar_limpia_establecimiento_anterior():
    bloque = HTML.split("async function chooseBusiness(id)")[1].split("function renderCustomInterface")[0]
    assert "auth/select-business" in bloque
    assert "currentBusinessCacheKey=String(id)" in bloque
    assert "clearCustomInterface()" in bloque
    assert "businessSelected=true" in bloque


def test_quedarme_en_este_establecimiento():
    assert 'id="businessCancel"' in HTML
    assert "Quedarme en este establecimiento del negocio" in HTML
    assert "businessSelected?'inline-block':'none'" in HTML


def test_ayuda_explica_cambio_sin_contrasena():
    assert "Volver a tu negocio" in HTML
    assert "sin volver a escribir tu contraseña" in HTML


def test_movil_misma_interfaz():
    asset = ROOT / "android/app/src/main/assets/index.html"
    if asset.exists():
        assert asset.read_text("utf-8") == HTML
