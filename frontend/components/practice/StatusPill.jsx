'use client'

import { statusClass, titleCase } from '@/lib/practice'

export default function StatusPill({ status, label, className = '' }) {
  if (!status) return null
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${statusClass(status)} ${className}`}
    >
      {label || titleCase(status)}
    </span>
  )
}
