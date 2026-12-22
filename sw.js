const CACHE_NAME = 'wander-calendar-v2';
const ASSETS = ['./','./index.html','./manifest.json'];
self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll(ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('wander-calendar-') && key !== CACHE_NAME).map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  // Never intercept maps, flight sites, other GitHub Pages projects or CDN assets.
  if (url.origin !== self.location.origin || !url.href.startsWith(self.registration.scope)) return;
  if (request.mode === 'navigate') {
    // Network first so new schedules and corrections do not remain stale.
    event.respondWith(fetch(request).catch(() => caches.match('./index.html')));
    return;
  }
  if (url.href === new URL('./manifest.json',self.registration.scope).href) {
    event.respondWith(fetch(request).catch(() => caches.match('./manifest.json')));
  }
});
