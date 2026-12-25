from pathlib import Path


def test_mobile_pwa_prefers_primary_host_and_redirects_to_github_pages_on_failure():
    source = Path("space/static/sw.js").read_text(encoding="utf-8")
    assert 'const FALLBACK_ORIGIN = "https://laffitacamargof-create.github.io"' in source
    assert 'const FALLBACK_BASE = "https://laffitacamargof-create.github.io/240-control-sytem/"' in source
    assert "fetch(request).then(response =>" in source
    assert "if (!response.ok) throw new Error" in source
    assert "Response.redirect(githubPagesFallback(request.url), 302)" in source
    assert "caches.match(BASE + \"index.html\")" in source


def test_mobile_pwa_never_caches_business_api_responses():
    source = Path("space/static/sw.js").read_text(encoding="utf-8")
    assert 'if (url.pathname.includes("/api/") || url.pathname.includes("/functions/v1/")) return;' in source
