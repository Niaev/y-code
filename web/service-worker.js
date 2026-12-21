const scope = self.registration.scope;
const prefix = `y-code:${scope}:`;
const name = prefix + '__BUILD_ID__';
const assets = __ASSETS__.map(path => new URL(path, scope).href);
const cached = new Set(assets);

self.addEventListener('install', event => {
  event.waitUntil(caches.open(name).then(cache => cache.addAll(assets)));
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) {
      if (key.startsWith(prefix) && key !== name) await caches.delete(key);
    }
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET') return;
  const url = new URL(event.request.url);
  if (event.request.mode === 'navigate') {
    url.search = '';
    url.hash = '';
  }
  if (!cached.has(url.href)) return;
  event.respondWith((async () => {
    const cache = await caches.open(name);
    return await cache.match(url.href) ?? fetch(event.request);
  })());
});
