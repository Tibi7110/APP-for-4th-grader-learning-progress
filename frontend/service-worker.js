'use strict';

// Only the public application shell is cached. Learning records and AI
// requests always use the live API, including when launched as an installed app.
const CACHE = 'raisa-shell-v1';
const SHELL = new Set(['/', '/index.html', '/app.js', '/styles.css', '/manifest.webmanifest', '/icon-192.png', '/icon-512.png']);

self.addEventListener('install', event => event.waitUntil(self.skipWaiting()));
self.addEventListener('activate', event => event.waitUntil((async () => {
  for (const key of await caches.keys()) {
    if (key.startsWith('raisa-shell-') && key !== CACHE) await caches.delete(key);
  }
  await self.clients.claim();
})()));
self.addEventListener('fetch', event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin || !SHELL.has(url.pathname)) return;
  event.respondWith((async () => {
    try {
      const response = await fetch(request);
      if (response.ok && !response.redirected) await caches.open(CACHE).then(cache => cache.put(request, response.clone())).catch(() => {});
      return response;
    } catch (error) {
      const cached = await caches.match(request, { cacheName: CACHE });
      if (cached) return cached;
      throw error;
    }
  })());
});
