from pathlib import Path
STATIC=Path(__file__).resolve().parents[1]/"static"
def test_sin_pie_tecnico():
    html=(STATIC/"index.html").read_text(encoding="utf-8")
    for txt in ["Base original","Hugging Face Spaces","footerDb","footerVersion","GitHub Pages",
                "Base de datos original","Comprobando disponibilidad de data.CAB"]:
        assert txt not in html, txt
    # La cabecera de versión que inyecta la publicación (clase .build) nunca
    # se ve: CSS con !important en todos los anchos y retirada por JS.
    assert ".build{display:none!important}" in html
    assert 'document.querySelectorAll(".build")' in html
    assert "Estado de los datos" in html
