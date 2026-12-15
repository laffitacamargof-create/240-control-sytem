from pathlib import Path
STATIC=Path(__file__).resolve().parents[1]/"static"
def test_sin_pie_tecnico():
    html=(STATIC/"index.html").read_text(encoding="utf-8")
    for txt in ["Base original","Hugging Face Spaces","footerDb","footerVersion","GitHub Pages"]:
        assert txt not in html, txt
    assert ".build{display:none!important}" in html
