// Shared vocabulary and formatting for the practice module.

export const MATTER_CATEGORIES = [
  { id: 'labor', label: 'Labor & employment' },
  { id: 'family', label: 'Family & personal status' },
  { id: 'administrative', label: 'Administrative' },
  { id: 'criminal', label: 'Criminal' },
  { id: 'civil', label: 'Civil' },
  { id: 'commercial', label: 'Commercial & corporate' },
  { id: 'real_estate', label: 'Real estate' },
  { id: 'tax', label: 'Tax & customs' },
  { id: 'ip', label: 'Intellectual property' },
  { id: 'immigration', label: 'Immigration' },
  { id: 'other', label: 'Other' },
]

export const MATTER_STATUSES = [
  { id: 'intake', label: 'Intake' },
  { id: 'active', label: 'Active' },
  { id: 'pending', label: 'Pending' },
  { id: 'hearing', label: 'At hearing' },
  { id: 'closed', label: 'Closed' },
  { id: 'archived', label: 'Archived' },
]

export const PRIORITIES = ['low', 'normal', 'high', 'critical']

export const EVENT_TYPES = [
  { id: 'hearing', label: 'Court hearing' },
  { id: 'filing', label: 'Filing / submission' },
  { id: 'deadline', label: 'Deadline' },
  { id: 'meeting', label: 'Client meeting' },
  { id: 'consultation', label: 'Consultation' },
  { id: 'appeal', label: 'Appeal' },
  { id: 'execution', label: 'Execution' },
  { id: 'other', label: 'Other' },
]

export const DOCUMENT_KINDS = [
  { id: 'pleading', label: 'Pleading' },
  { id: 'evidence', label: 'Evidence' },
  { id: 'contract', label: 'Contract' },
  { id: 'correspondence', label: 'Correspondence' },
  { id: 'court', label: 'Court document' },
  { id: 'invoice', label: 'Invoice' },
  { id: 'other', label: 'Other' },
]

export const INTAKE_STATUSES = [
  { id: 'new', label: 'New' },
  { id: 'reviewing', label: 'Reviewing' },
  { id: 'converted', label: 'Converted' },
  { id: 'declined', label: 'Declined' },
  { id: 'accepted', label: 'Accepted' },
]

export const INVOICE_STATUSES = ['draft', 'sent', 'paid', 'overdue', 'void']

const STATUS_TONES = {
  active: 'emerald',
  hearing: 'indigo',
  pending: 'amber',
  intake: 'sky',
  reviewing: 'sky',
  new: 'amber',
  closed: 'slate',
  archived: 'slate',
  draft: 'slate',
  sent: 'indigo',
  paid: 'emerald',
  overdue: 'red',
  void: 'slate',
  accepted: 'emerald',
  converted: 'emerald',
  declined: 'red',
  cancelled: 'slate',
  expired: 'red',
  signed: 'emerald',
  approved: 'emerald',
  rejected: 'red',
  scheduled: 'sky',
  completed: 'emerald',
  adjourned: 'amber',
  low: 'slate',
  normal: 'sky',
  high: 'amber',
  critical: 'red',
}

const TONE_CLASSES = {
  emerald: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  amber: 'bg-amber-50 text-amber-700 border-amber-200',
  red: 'bg-red-50 text-red-700 border-red-200',
  sky: 'bg-sky-50 text-sky-700 border-sky-200',
  indigo: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  slate: 'bg-slate-100 text-slate-600 border-slate-200',
}

export function statusTone(status) {
  return STATUS_TONES[status] || 'slate'
}

export function statusClass(status) {
  return TONE_CLASSES[statusTone(status)]
}

export function titleCase(value) {
  if (!value) return ''
  return String(value)
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

export function money(value, currency = 'DZD') {
  const amount = Number(value || 0)
  return `${amount.toLocaleString('en-US', { maximumFractionDigits: 2 })} ${currency || 'DZD'}`
}

export function dateLabel(value, locale = 'en-GB', withYear = true) {
  if (!value) return '—'
  const date = new Date(value.endsWith?.('Z') ? value : `${value}Z`)
  if (Number.isNaN(date.getTime())) return '—'
  return date.toLocaleDateString(locale, {
    day: 'numeric',
    month: 'short',
    ...(withYear ? { year: 'numeric' } : {}),
  })
}

export function dayLabel(value, locale = 'en-GB') {
  if (!value) return '—'
  const date = new Date(value.endsWith?.('Z') ? value : `${value}Z`)
  if (Number.isNaN(date.getTime())) return '—'
  return date.toLocaleDateString(locale, { weekday: 'short', day: 'numeric', month: 'short' })
}

export function timeLabel(value, locale = 'en-GB') {
  if (!value) return ''
  const date = new Date(value.endsWith?.('Z') ? value : `${value}Z`)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' })
}

export function dateTimeLabel(value, locale = 'en-GB') {
  if (!value) return '—'
  return `${dateLabel(value, locale)} · ${timeLabel(value, locale)}`
}

export function isoDateInput(value) {
  if (!value) return ''
  const date = new Date(value.endsWith?.('Z') ? value : `${value}Z`)
  if (Number.isNaN(date.getTime())) return ''
  return date.toISOString().slice(0, 10)
}

export function isoLocalInput(value) {
  if (!value) return ''
  const date = new Date(value.endsWith?.('Z') ? value : `${value}Z`)
  if (Number.isNaN(date.getTime())) return ''
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export function readParam(name) {
  if (typeof window === 'undefined') return ''
  return new URLSearchParams(window.location.search).get(name) || ''
}

export function publicBase() {
  if (typeof window === 'undefined') return ''
  return window.location.origin
}

export function fileSize(bytes) {
  const value = Number(bytes || 0)
  if (value < 1024) return `${value} B`
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`
  return `${(value / (1024 * 1024)).toFixed(1)} MB`
}

export function categoryLabel(id) {
  return MATTER_CATEGORIES.find((item) => item.id === id)?.label || titleCase(id || 'other')
}

export function eventTypeLabel(id) {
  return EVENT_TYPES.find((item) => item.id === id)?.label || titleCase(id || 'event')
}

export async function copyText(value) {
  try {
    await navigator.clipboard.writeText(value)
    return true
  } catch {
    return false
  }
}
