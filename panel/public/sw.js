// Lets Chrome offer "Install app" when the panel is opened over USB, and keeps a copy of the
// panel itself so it still opens (and says "Not connected") while the Mac is off. API calls
// are never cached.
const CACHE = 'macdeck-panel-v1'

self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', (event) => event.waitUntil(self.clients.claim()))

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url)
  if (event.request.method !== 'GET' || url.pathname.startsWith('/api/')) return
  event.respondWith(
    fetch(event.request)
      .then((response) => {
        const copy = response.clone()
        caches.open(CACHE).then((cache) => cache.put(event.request, copy)).catch(() => {})
        return response
      })
      .catch(() => caches.match(event.request).then((hit) => hit || caches.match('./'))),
  )
})
