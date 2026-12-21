const scope = self.registration.scope;
const prefix = `y-code:${scope}:`;
const name = prefix + '__BUILD_ID__';
const assets = [
  './', './index.html', './embed/', './site.css', './app.mjs', './writing.mjs', './reader.mjs',
  './drawing.mjs', './alphabet.mjs', './python.mjs', './manifest.webmanifest',
  './assets/y-code.svg', './assets/y-code-192.png', './assets/y-code-512.png',
  './assets/space-grotesk-latin-wght-normal.woff2', './assets/ibm-plex-mono-latin-400-normal.woff2',
  './runtime/pyodide.mjs', './runtime/pyodide.asm.mjs', './runtime/pyodide.asm.wasm',
  './runtime/pyodide-lock.json', './runtime/python_stdlib.zip', './runtime/y-code-python.zip',
].map(path => new URL(path, scope).href);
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
