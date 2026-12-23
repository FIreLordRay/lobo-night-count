// Opens with no signal: shows the copy saved on the phone right away, and fetches a newer one for next time.
const CACHE = 'night-count';
const FILES = ['./', 'manifest.webmanifest', 'img/lobo.webp', 'img/icon-192.png', 'fonts/archivo.woff2', 'fonts/space-mono-700.woff2'];
addEventListener('install', e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => skipWaiting())));
addEventListener('activate', e => e.waitUntil(clients.claim()));
addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(caches.open(CACHE).then(async c => {
    const saved = await c.match(e.request, {ignoreSearch: true});
    const fresh = fetch(e.request, {cache: 'no-cache'}).then(async r => { if (r.ok) await c.put(e.request, r.clone()); return r; });
    if (!saved) return fresh;
    e.waitUntil(fresh.catch(() => {}));
    return saved;
  }));
});
