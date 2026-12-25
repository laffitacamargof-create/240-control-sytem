"""Regresión: los botones del selector abren el establecimiento del negocio (web y app)."""
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
SW = (STATIC / "sw.js").read_text(encoding="utf-8")


def test_declaraciones_no_quedan_en_comentario():
    # El comentario de acceso se tragaba loadSeq y demás declaraciones en la
    # misma línea; showHome() lanzaba ReferenceError y el botón no hacía nada.
    assert "negocio.let loadSeq" not in HTML
    assert "\nlet loadSeq=0;let editorType=null;" in HTML
    assert HTML.index("let loadSeq=0") < HTML.index("function showHome()")


def test_boton_negocio_llama_choose_business():
    assert "button.onclick=()=>chooseBusiness(b.id)" in HTML
    assert "async function chooseBusiness(id)" in HTML


def test_error_al_abrir_se_muestra_no_silencio():
    # Todo el arranque de chooseBusiness va dentro del try: cualquier fallo
    # se escribe en businessError en vez de dejar el botón muerto.
    inicio = HTML.index("async function chooseBusiness(id)")
    bloque = HTML[inicio:inicio+900]
    assert bloque.index("try{") < bloque.index("showHome()")
    assert "catch(e){$('businessError').textContent=e.message}" in bloque


def test_cache_actualizada():
    assert "v54" in SW
