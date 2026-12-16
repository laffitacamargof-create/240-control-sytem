from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML = (ROOT / "space/static/index.html").read_text(encoding="utf-8")
SW = (ROOT / "space/static/sw.js").read_text(encoding="utf-8")


def test_nada_abre_antes_de_acceder_con_contrasena():
    assert "body:not(.cs240-business-open) .app" in HTML
    assert "let authToken='';" in HTML
    assert "localStorage.getItem('cs240_access_token')" not in HTML
    assert "if(!accessGranted)throw new Error('Accede al sistema" in HTML
    assert "if(!accessGranted||!businessSelected)" in HTML
    assert "setAccessGranted(false);\ninit();" in HTML


def test_orden_acceder_selector_negocio_y_volver_sin_contrasena():
    login = HTML.index("$('loginForm').addEventListener")
    grant = HTML.index("setAccessGranted(true);localStorage.setItem('cs240_access_token'", login)
    picker = HTML.index("await showBusinessPicker(data.businesses||[])", login)
    assert login < grant < picker
    assert "async function backToChain()" in HTML
    assert "api('auth/businesses')" in HTML
    assert "document.body.classList.add('cs240-business-open')" in HTML
    assert "Nada se abre antes de pulsar <strong>Acceder al sistema</strong>" in HTML


def test_sin_cache_auth_y_cache_shell_actualizada():
    assert "!p.startsWith('auth/')" in HTML
    assert "offline-v53" in SW
