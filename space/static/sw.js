const BASE = new URL("./", self.registration.scope).pathname;
const PAGES_ORIGIN = "https://laffitacamargof-create.github.io";
const PAGES_BASE = "https://laffitacamargof-create.github.io/240-control-sytem/";
const CACHE = "240-control-system-shell-v7";
const SHELL = [BASE, BASE + "index.html", BASE + "manifest.webmanifest", BASE + "icon.svg"];

function pagesUrl(requestUrl) {
  const requested = new URL(requestUrl);
  const relativePath = requested.pathname.replace(/^\\/+/, "") + requested.search;
  return new URL(relativePath, PAGES_BASE).href;
}

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});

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
    event.respondWith(
      fetch(request).then(response => {
        if (!response.ok) throw new Error("Primary app host returned HTTP " + response.status);
        caches.open(CACHE).then(cache => cache.put(BASE, response.clone()));
        return response;
      }).catch(() => {
        // GitHub Pages is the primary entry point. Other mirrors redirect here
        // when unavailable; the Pages installation falls back to its cached shell offline.
        if (self.location.origin !== PAGES_ORIGIN) {
          return Response.redirect(pagesUrl(request.url), 302);
        }
        return caches.match(BASE);
      })
    );
    return;
  }

  if (SHELL.includes(url.pathname)) {
    event.respondWith(caches.match(request).then(cached => cached || fetch(request)));
  }
});
