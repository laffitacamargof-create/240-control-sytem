"""Sin boton Inicio redundante: queda Cerrar sesion en la cabecera."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / "static/index.html").read_text(encoding="utf-8")

def test_no_hay_boton_inicio():
    assert "homeButton" not in HTML
    assert ">Inicio</button>" not in HTML

def test_queda_cerrar_sesion():
    assert 'id="logoutButton"' in HTML
    assert ">Cerrar sesión</button>" in HTML

def test_ayuda_sin_inicio():
    assert "Pulsa <strong>Inicio</strong>" not in HTML
    assert "pulsa <strong>Cerrar sesión</strong> en la cabecera" in HTML
