const BASE = new URL("./", self.registration.scope).pathname;
const FALLBACK_ORIGIN = "https://laffitacamargof-create.github.io";
const FALLBACK_BASE = "https://laffitacamargof-create.github.io/240-control-sytem/";
const CACHE = "240-control-system-shell-offline-v55";
const SHELL = [BASE, BASE + "index.html", BASE + "manifest.webmanifest", BASE + "icon.svg", BASE + "corporativa.html", BASE + "capacidades.html", BASE + "conector-ia.html", BASE + "sincronizador.html"];

function githubPagesFallback(requestUrl) {
  const requested = new URL(requestUrl);
  const relativePath = requested.pathname.replace(/^\/+/, "") + requested.search;
  return new URL(relativePath, FALLBACK_BASE).href;
}

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => Promise.all(SHELL.map(path => cache.add(path).catch(() => null)))).then(() => self.skipWaiting()));
});

self.addEventListener("message", event => { if (event.data && event.data.type === "SKIP_WAITING") self.skipWaiting(); });

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(key => key.startsWith("240-control-system-shell-") && key !== CACHE)
        .map(key => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.includes("/api/") || url.pathname.includes("/functions/v1/")) return;

  if (request.mode === "navigate") {
    // Cuba: if the network hangs, serve the cached shell quickly instead
    // of a blank screen; the app then shows its last data and retries.
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 5000);
    event.respondWith(
      fetch(request, { signal: controller.signal }).then(response => {
        clearTimeout(timer);
        if (!response.ok) throw new Error("Primary app host returned HTTP " + response.status);
        const copy = response.clone(); caches.open(CACHE).then(cache => { cache.put(BASE, copy.clone()); cache.put(BASE + "index.html", copy); });
        return response;
      }).catch(() => {
        clearTimeout(timer);
        // Vercel is the preferred mobile entry point. If it is unavailable,
        // move the navigation to the mirrored GitHub Pages PWA. GitHub Pages
        // then falls back to its locally cached shell when offline.
        if (self.location.origin !== FALLBACK_ORIGIN) {
          return Response.redirect(githubPagesFallback(request.url), 302);
        }
        return caches.match(BASE).then(cached => cached || caches.match(BASE + "index.html")).then(cached => cached || new Response("<!doctype html><html lang=\"es\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>240 Control System</title><body style=\"font-family:Arial,sans-serif;padding:24px\"><h1>240 Control System</h1><p>Sin conexión. Vuelve a intentarlo cuando regrese la red; la aplicación conservará la última actualización guardada.</p></body></html>", {headers: {"Content-Type": "text/html; charset=utf-8"}}));
      })
    );
    return;
  }

  if (SHELL.includes(url.pathname)) {
    event.respondWith(caches.match(request).then(cached => {
      const network = fetch(request).then(response => {
        if (response.ok) caches.open(CACHE).then(cache => cache.put(request, response.clone()));
        return response;
      }).catch(() => cached);
      return cached || network.then(response => response || new Response("", {status: 504}));
    }));
  }
});
