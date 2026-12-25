"""Compatibilidad Android reciente: web, PWA y asset móvil sin tocar botones."""
from pathlib import Path
import re
STATIC = Path(__file__).resolve().parents[1] / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
SW = (STATIC / "sw.js").read_text(encoding="utf-8")

def test_viewport_y_teclado_android():
    assert "width=device-width,initial-scale=1,viewport-fit=cover" in HTML
    assert "interactive-widget=resizes-content" in HTML
    assert "text-size-adjust:100%" in HTML

def test_polyfills_webview():
    for texto in ("flatMap", "fromEntries", "AbortController", "closest", "Promise.prototype"):
        assert texto in HTML

def test_fallback_dvh_safe_area_y_pantalla_estrecha():
    assert "@supports not (height:100dvh)" in HTML
    assert "@supports not (padding:env(safe-area-inset-bottom))" in HTML
    assert "@media(max-width:360px)" in HTML
    assert "touch-action:pan-x pan-y" in HTML
    assert "-webkit-overflow-scrolling:touch" in HTML

def test_offline_y_autoactualizacion_pwa():
    assert "shell-offline-v55" in SW
    assert "cache.add(path).catch" in SW
    assert "SKIP_WAITING" in SW
    assert "reg.update()" in HTML
    assert "controllerchange" in HTML

def test_botones_intactos_y_ayuda():
    assert len(re.findall(r"<button\b", HTML)) == 69
    assert "teléfonos Android recientes" in HTML
    assert "Descargar PDF" not in HTML
