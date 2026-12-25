"""Offline persistence (Cuba): last read-only data stays visible, automatic
retry with backoff, no session/screen loss when the connection drops."""
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
SW = (STATIC / "sw.js").read_text(encoding="utf-8")


def test_readonly_data_cache_in_browser():
    assert "cs240_data_cache_v1:" in HTML
    assert "function readDataCache" in HTML
    assert "function writeDataCache" in HTML
    # Writes and admin/platform endpoints are never cached.
    assert "method==='GET'&&cacheablePath(path)" in HTML
    assert "!p.startsWith('admin/')" in HTML
    assert "!p.startsWith('platform/')" in HTML


def test_offline_serves_last_update_with_visible_state():
    assert "Sin conexión · mostrando la última actualización" in HTML
    assert "reintentando automáticamente" in HTML
    assert "if(cached){markStale(cached.t);return cached.data}" in HTML
    assert "[502,503,504].includes(r.status)" in HTML


def test_automatic_retry_backoff_and_online_recovery():
    assert "function scheduleRetry" in HTML
    assert "Math.min(retryDelay*2,60000)" in HTML
    assert "window.addEventListener('offline'" in HTML
    assert "window.addEventListener('online'" in HTML
    assert "function retryNow()" in HTML
    # Latest user intent is what keeps retrying.
    assert "retryAction=()=>openModule(id)" in HTML
    assert "scheduleRetry(()=>loadTable())" in HTML
    assert "scheduleRetry(()=>init())" in HTML


def test_no_session_or_screen_loss_on_network_failure():
    # Network error with a session must not bounce to the login veil.
    assert "if(e.network&&authToken&&accessGranted&&businessSelected){$('loginVeil').style.display='none'" in HTML
    # Visible table is kept instead of being wiped by an error box.
    assert "hasVisibleData" in HTML
    assert "se mantiene la última actualización visible" in HTML
    # Cached data is dropped on logout and on 401.
    assert "clearDataCache();currentBusinessCacheKey='';localStorage.removeItem('cs240_access_token')" in HTML
    assert "if(r.status===401)clearDataCache()" in HTML


def test_service_worker_shell_survives_hanging_network():
    assert "240-control-system-shell-offline-v55" in SW
    assert "setTimeout(() => controller.abort(), 5000)" in SW
    assert "caches.match(BASE + \"index.html\")" in SW
    # Business API responses are still never cached by the service worker.
    assert 'url.pathname.includes("/api/")' in SW
    assert 'url.pathname.includes("/functions/v1/")' in SW


def test_truncated_response_keeps_last_update_and_retries():
    # «unexpected end of stream»: el cuerpo cortado es corte de red, no
    # un dato nuevo ni un error técnico para el usuario.
    assert "function networkErrorMessage(e)" in HTML
    assert "unexpected end of stream" in HTML
    assert "const text=await r.text();" in HTML
    assert "const data=text?JSON.parse(text):{};" in HTML
    api = HTML.split("async function api(path,options={}){", 1)[1].split("function fmtValue", 1)[0]
    assert "if(cached){markStale(cached.t);return cached.data}" in api
    assert "scheduleRetry()" in api
    assert "networkErrorMessage(err)||err.message" in HTML
    assert "se mantiene la última actualización" in HTML
