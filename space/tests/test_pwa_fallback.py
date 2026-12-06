from pathlib import Path


def test_github_pages_is_the_primary_pwa_host_and_offline_fallback():
    source = Path("space/static/sw.js").read_text(encoding="utf-8")
    assert 'const PAGES_ORIGIN = "https://laffitacamargof-create.github.io"' in source
    assert 'const PAGES_BASE = "https://laffitacamargof-create.github.io/240-control-sytem/"' in source
    assert 'const CACHE = "240-control-system-shell-v7"' in source
    assert "fetch(request).then(response =>" in source
    assert "if (!response.ok) throw new Error" in source
    assert "if (self.location.origin !== PAGES_ORIGIN)" in source
    assert "Response.redirect(pagesUrl(request.url), 302)" in source
    assert "return caches.match(BASE)" in source
    assert "Vercel" not in source


def test_mobile_pwa_never_caches_business_api_responses():
    source = Path("space/static/sw.js").read_text(encoding="utf-8")
    assert 'if (url.pathname.includes("/api/") || url.pathname.includes("/functions/v1/")) return;' in source


def test_public_interface_does_not_expose_private_hosting_provider():
    source = Path("space/static/index.html").read_text(encoding="utf-8")
    assert "Hugging Face" not in source
    assert "hf.space" not in source
    assert "vercel.app" not in source
    assert "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fmcp" in source
