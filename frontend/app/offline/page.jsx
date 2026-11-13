'use client'

import Link from 'next/link'
import { CloudOff, RefreshCw, Scale, WifiOff } from 'lucide-react'

export default function OfflinePage() {
  return (
    <div className="min-h-screen bg-gradient-hero py-16">
      <div className="container mx-auto max-w-lg px-4">
        <div className="mb-6 flex items-center justify-center gap-2">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary-900 text-accent-300">
            <Scale className="h-5 w-5" />
          </span>
          <div className="leading-none">
            <span className="block font-serif text-xl font-bold text-primary-950">Ostade</span>
            <span className="mt-1 block text-[9px] font-semibold uppercase tracking-[0.22em] text-accent-600">
              for lawyers
            </span>
          </div>
        </div>

        <div className="rounded-2xl border border-primary-100 bg-white p-6 text-center shadow-sm">
          <span className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-primary-50 text-primary-500">
            <WifiOff className="h-8 w-8" />
          </span>
          <h1 className="mt-4 font-serif text-2xl font-bold text-primary-900">You are offline</h1>
          <p className="mx-auto mt-2 max-w-sm text-sm leading-relaxed text-primary-600">
            Ostade cannot reach the server right now. Your case data stays private and is never stored on this
            device by the browser. Reconnect to open matters, invoices and signatures.
          </p>

          <div className="mt-5 flex flex-wrap justify-center gap-2">
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="btn-primary inline-flex items-center gap-2 py-2 text-sm"
            >
              <RefreshCw className="h-4 w-4" /> Try again
            </button>
            <Link href="/" className="btn-secondary inline-flex items-center gap-2 py-2 text-sm">
              Back to home
            </Link>
          </div>

          <div className="mt-6 flex items-start gap-2 rounded-xl border border-primary-100 bg-primary-50/50 p-3 text-start text-[11px] text-primary-500">
            <CloudOff className="mt-0.5 h-4 w-4 shrink-0 text-primary-400" />
            <span>
              The desktop app keeps an offline law base and your local files. The web app only caches this page and
              its interface; it never caches your API responses.
            </span>
          </div>
        </div>
      </div>
    </div>
  )
}
