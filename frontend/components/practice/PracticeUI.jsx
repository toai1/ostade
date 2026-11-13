'use client'

import { useState } from 'react'
import { AlertTriangle, Check, Copy, Loader2 } from 'lucide-react'
import { copyText } from '@/lib/practice'

export const INPUT =
  'w-full rounded-xl border border-primary-200 bg-white px-3 py-2 text-sm text-primary-900 placeholder:text-primary-300 outline-none transition-colors focus:border-primary-400 focus:ring-2 focus:ring-primary-100'

export const TEXTAREA = `${INPUT} min-h-[92px] resize-y`

export const SELECT = `${INPUT} appearance-none`

export const LABEL = 'block text-[10px] font-semibold uppercase tracking-wide text-primary-400 mb-1'

export function Spinner({ label = 'Loading…' }) {
  return (
    <div className="flex min-h-[40vh] items-center justify-center gap-2 text-primary-400">
      <Loader2 className="h-5 w-5 animate-spin" />
      <span className="text-sm">{label}</span>
    </div>
  )
}

export function Notice({ tone = 'error', children, onClose }) {
  const tones = {
    error: 'border-red-200 bg-red-50 text-red-700',
    success: 'border-emerald-200 bg-emerald-50 text-emerald-700',
    info: 'border-sky-200 bg-sky-50 text-sky-700',
    warning: 'border-amber-200 bg-amber-50 text-amber-800',
  }
  if (!children) return null
  return (
    <div className={`mb-4 flex items-start gap-2 rounded-xl border px-3 py-2 text-xs ${tones[tone] || tones.info}`}>
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
      <span className="flex-1 whitespace-pre-line">{children}</span>
      {onClose ? (
        <button type="button" onClick={onClose} className="opacity-60 hover:opacity-100" aria-label="Dismiss">
          ✕
        </button>
      ) : null}
    </div>
  )
}

export function Section({ title, subtitle, action, children, className = '' }) {
  return (
    <section className={`rounded-2xl border border-primary-100 bg-white p-5 ${className}`}>
      {(title || action) && (
        <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
          <div>
            {title ? <h2 className="text-sm font-semibold text-primary-900">{title}</h2> : null}
            {subtitle ? <p className="mt-0.5 text-[11px] text-primary-400">{subtitle}</p> : null}
          </div>
          {action}
        </div>
      )}
      {children}
    </section>
  )
}

export function Field({ label, hint, children, className = '' }) {
  return (
    <div className={className}>
      {label ? <label className={LABEL}>{label}</label> : null}
      {children}
      {hint ? <p className="mt-1 text-[10px] text-primary-400">{hint}</p> : null}
    </div>
  )
}

export function CopyButton({ value, label = 'Copy link', className = '' }) {
  const [done, setDone] = useState(false)
  const copy = async () => {
    const ok = await copyText(value || '')
    if (ok) {
      setDone(true)
      setTimeout(() => setDone(false), 1800)
    }
  }
  return (
    <button
      type="button"
      onClick={copy}
      disabled={!value}
      className={`inline-flex items-center gap-1.5 rounded-lg border border-primary-200 bg-white px-2.5 py-1.5 text-[11px] font-medium text-primary-700 transition-colors hover:bg-primary-50 disabled:opacity-40 ${className}`}
    >
      {done ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
      {done ? 'Copied' : label}
    </button>
  )
}

export function Empty({ icon: Icon, title, text, action }) {
  return (
    <div className="rounded-xl border border-dashed border-primary-200 bg-primary-50/30 px-4 py-8 text-center">
      {Icon ? <Icon className="mx-auto h-7 w-7 text-primary-300" /> : null}
      <p className="mt-2 text-sm font-semibold text-primary-800">{title}</p>
      {text ? <p className="mx-auto mt-1 max-w-md text-xs text-primary-500">{text}</p> : null}
      {action ? <div className="mt-3">{action}</div> : null}
    </div>
  )
}

export function Tabs({ items, value, onChange }) {
  return (
    <div className="flex flex-wrap gap-1 rounded-xl border border-primary-100 bg-primary-50/60 p-1">
      {items.map((item) => (
        <button
          key={item.id}
          type="button"
          onClick={() => onChange(item.id)}
          className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[11px] font-semibold transition-colors ${
            value === item.id ? 'bg-white text-primary-900 shadow-sm' : 'text-primary-500 hover:text-primary-800'
          }`}
        >
          {item.icon ? <item.icon className="h-3.5 w-3.5" /> : null}
          {item.label}
          {item.count !== undefined ? (
            <span className="rounded-full bg-primary-100 px-1.5 text-[10px] text-primary-600">{item.count}</span>
          ) : null}
        </button>
      ))}
    </div>
  )
}
