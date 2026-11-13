'use client'

import { useEffect } from 'react'

const DESKTOP_GLOBALS = ['mizan', 'convertx']

/**
 * Registers the service worker for the installable web app.
 *
 * The Electron desktop build already ships an offline runtime and a local API,
 * so the service worker is skipped when the app is hosted inside the desktop
 * shell (``window.mizan`` or the older ``window.convertx`` bridge).
 */
export default function PwaRegister() {
  useEffect(() => {
    if (typeof window === 'undefined') return
    if (DESKTOP_GLOBALS.some((name) => Boolean(window[name]))) return
    if (process.env.NODE_ENV !== 'production') return
    if (!('serviceWorker' in navigator)) return

    const register = async () => {
      try {
        const registration = await navigator.serviceWorker.register('/sw.js', { scope: '/' })
        registration.addEventListener('updatefound', () => {
          const next = registration.installing
          if (!next) return
          next.addEventListener('statechange', () => {
            if (next.state === 'installed' && navigator.serviceWorker.controller) {
              next.postMessage('SKIP_WAITING')
            }
          })
        })
      } catch {
        // A failed registration must never break the app; the web UI works
        // without a service worker, it just loses the offline shell.
      }
    }

    if (document.readyState === 'complete') {
      register()
    } else {
      window.addEventListener('load', register, { once: true })
      return () => window.removeEventListener('load', register)
    }
    return undefined
  }, [])

  return null
}
