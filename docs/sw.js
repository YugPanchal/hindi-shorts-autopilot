self.addEventListener('install', (e) => {
  self.skipWaiting();
});
self.addEventListener('activate', (e) => {
  e.waitUntil(self.clients.claim());
});
self.addEventListener('fetch', (e) => {
  // Always let GitHub API requests go straight to network
  if (e.request.url.includes('api.github.com')) return;
  e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
});
