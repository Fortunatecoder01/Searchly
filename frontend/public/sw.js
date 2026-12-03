/* Searchly PWA: cache only the public offline screen, never account/API data. */
const CACHE = 'searchly-pwa-offline-v1';
const OFFLINE = '/pwa/offline.html';
const APP_ROUTES = new Set(['/', '/search', '/agent', '/applications']);

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const response = await fetch(OFFLINE, {cache: 'reload', credentials: 'same-origin'});
    if (!response.ok || response.redirected ||
        !(response.headers.get('content-type') || '').includes('text/html') ||
        !(await response.clone().text()).includes('Searchly — Offline')) {
      throw new Error('Searchly offline page unavailable');
    }
    const cache = await caches.open(CACHE);
    await cache.put(OFFLINE, response);
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) {
      if (key.startsWith('searchly-pwa-offline-') && key !== CACHE) {
        await caches.delete(key);
      }
    }
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  const url = new URL(request.url);
  // API calls, assets, mutations, external sites and private downloads pass through untouched.
  if (request.method !== 'GET' || request.mode !== 'navigate' ||
      url.origin !== self.location.origin || !APP_ROUTES.has(url.pathname)) return;
  event.respondWith((async () => {
    try {
      return await fetch(request);
    } catch {
      return (await caches.match(OFFLINE, {cacheName: CACHE})) ||
        new Response('Searchly requires an internet connection.', {
          status: 503, headers: {'Content-Type': 'text/plain; charset=utf-8'}
        });
    }
  })());
});
