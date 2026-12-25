from pathlib import Path
HTML=(Path(__file__).resolve().parents[1]/"static"/"index.html").read_text(encoding="utf-8")
def test_ayuda_abre_directo_sin_dropdown():
    assert "onclick=\"event.preventDefault();menuAction('sobre')\">Ayuda</summary>" in HTML
    assert 'data-group="Ayuda" hidden' in HTML
    assert "abre directamente esta guía, sin pestaña ni menú previo" in HTML
    assert HTML.count("<button")==69
