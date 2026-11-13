/* Ostade service worker.
 *
 * The web app is a static export, so the shell can be cached safely. We never
 * cache API responses: case data, invoices and signatures must always come
 * from the server and respect the signed-in user's permissions. API calls made
 * while offline fail normally and the UI shows its own offline message.
 */
const SHELL_CACHE = 'ostade-shell-v2'
const ASSET_CACHE = 'ostade-assets-v2'
const SHELL = ['/', '/offline/', '/manifest.webmanifest', '/icon-192.png', '/icon-512.png']

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches
      .open(SHELL_CACHE)
      .then((cache) => Promise.allSettled(SHELL.map((url) => cache.add(url))))
      .then(() => self.skipWaiting()),
  )
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      const keys = await caches.keys()
      await Promise.all(
        keys
          .filter((key) => key !== SHELL_CACHE && key !== ASSET_CACHE)
          .map((key) => caches.delete(key)),
      )
      await self.clients.claim()
    })(),
  )
})

self.addEventListener('message', (event) => {
  if (event.data === 'SKIP_WAITING') self.skipWaiting()
})

function isCacheableAsset(url) {
  if (url.origin !== self.location.origin) return false
  if (url.pathname.startsWith('/api/')) return false
  if (url.pathname === '/sw.js') return false
  return (
    url.pathname.startsWith('/_next/static/') ||
    /\.(?:css|js|mjs|woff2?|ttf|otf|png|jpe?g|gif|svg|webp|avif|ico|json|webmanifest)$/i.test(url.pathname)
  )
}

self.addEventListener('fetch', (event) => {
  const { request } = event
  if (request.method !== 'GET') return

  const url = new URL(request.url)
  if (url.origin !== self.location.origin) return
  if (url.pathname.startsWith('/api/')) return

  if (request.mode === 'navigate') {
    event.respondWith(
      (async () => {
        try {
          const response = await fetch(request)
          if (response && response.ok) {
            const cache = await caches.open(SHELL_CACHE)
            cache.put(request, response.clone()).catch(() => {})
          }
          return response
        } catch {
          const cached = await caches.match(request)
          if (cached) return cached
          const shell = await caches.match('/offline/')
          if (shell) return shell
          return new Response(
            '<!doctype html><meta charset="utf-8"><title>Offline — Ostade</title><body style="font-family:system-ui;background:#0c1524;color:#e9c85a;display:grid;place-items:center;min-height:100vh;margin:0"><div style="text-align:center"><h1>Ostade is offline</h1><p style="color:#9fb4d6">Reconnect to open this page.</p></div></body>',
            { headers: { 'Content-Type': 'text/html; charset=utf-8' } },
          )
        }
      })(),
    )
    return
  }

  if (!isCacheableAsset(url)) return

  event.respondWith(
    (async () => {
      const cached = await caches.match(request)
      if (cached) return cached
      try {
        const response = await fetch(request)
        if (response && response.ok) {
          const cache = await caches.open(ASSET_CACHE)
          cache.put(request, response.clone()).catch(() => {})
        }
        return response
      } catch {
        return cached || Response.error()
      }
    })(),
  )
})
