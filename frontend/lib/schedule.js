// Shared reference data and date helpers for the Ostade case schedule.

import { getLang, localeFor } from './locale'

export const CATEGORIES = [
  { id: 'labor', label: 'Labor & employment', short: 'Labor', color: '#0f766e' },
  { id: 'family', label: 'Family & personal status', short: 'Family', color: '#be123c' },
  { id: 'administrative', label: 'Administrative', short: 'Administrative', color: '#7c3aed' },
  { id: 'criminal', label: 'Criminal', short: 'Criminal', color: '#b91c1c' },
  { id: 'civil', label: 'Civil', short: 'Civil', color: '#1d4ed8' },
  { id: 'commercial', label: 'Commercial & corporate', short: 'Commercial', color: '#a16207' },
  { id: 'real_estate', label: 'Real estate', short: 'Real estate', color: '#0369a1' },
  { id: 'tax', label: 'Tax & customs', short: 'Tax', color: '#4d7c0f' },
  { id: 'ip', label: 'Intellectual property', short: 'IP', color: '#9333ea' },
  { id: 'immigration', label: 'Immigration', short: 'Immigration', color: '#0e7490' },
  { id: 'other', label: 'Other', short: 'Other', color: '#475569' },
]

export const CATEGORY_MAP = Object.fromEntries(CATEGORIES.map((c) => [c.id, c]))

export const EVENT_TYPES = [
  { id: 'hearing', label: 'Court hearing', icon: 'gavel' },
  { id: 'filing', label: 'Filing / submission', icon: 'file' },
  { id: 'deadline', label: 'Deadline', icon: 'alarm' },
  { id: 'meeting', label: 'Client meeting', icon: 'users' },
  { id: 'consultation', label: 'Consultation', icon: 'chat' },
  { id: 'appeal', label: 'Appeal', icon: 'scale' },
  { id: 'execution', label: 'Execution', icon: 'stamp' },
  { id: 'other', label: 'Other', icon: 'dot' },
]

export const EVENT_TYPE_MAP = Object.fromEntries(EVENT_TYPES.map((t) => [t.id, t]))

export const STATUSES = [
  { id: 'scheduled', label: 'Scheduled', color: '#2563eb' },
  { id: 'completed', label: 'Completed', color: '#059669' },
  { id: 'adjourned', label: 'Adjourned', color: '#d97706' },
  { id: 'cancelled', label: 'Cancelled', color: '#dc2626' },
]

export const STATUS_MAP = Object.fromEntries(STATUSES.map((s) => [s.id, s]))

export const PRIORITIES = [
  { id: 'low', label: 'Low', color: '#64748b' },
  { id: 'normal', label: 'Normal', color: '#3e5a88' },
  { id: 'high', label: 'High', color: '#d97706' },
  { id: 'critical', label: 'Critical', color: '#dc2626' },
]

export const PRIORITY_MAP = Object.fromEntries(PRIORITIES.map((p) => [p.id, p]))

export const REMINDER_OPTIONS = [
  { id: -1, label: 'No reminder' },
  { id: 0, label: 'At the start' },
  { id: 10, label: '10 minutes before' },
  { id: 30, label: '30 minutes before' },
  { id: 60, label: '1 hour before' },
  { id: 120, label: '2 hours before' },
  { id: 360, label: '6 hours before' },
  { id: 1440, label: '1 day before' },
  { id: 2880, label: '2 days before' },
  { id: 10080, label: '1 week before' },
]

export const REMINDER_MAP = Object.fromEntries(REMINDER_OPTIONS.map((r) => [r.id, r]))

export const DEFAULT_SETTINGS = {
  desktop_notifications: true,
  in_app_toasts: true,
  sound: false,
  default_reminder_minutes: 60,
  quiet_hours_enabled: false,
  quiet_from: '22:00',
  quiet_to: '07:00',
  week_starts_monday: true,
}

export const WEEKDAYS_MONDAY = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
export const WEEKDAYS_SUNDAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

// Short weekday labels in the current language, starting on Monday or Sunday.
export function getWeekdays(mondayFirst = true) {
  const lang = getLang()
  const base = mondayFirst ? new Date(2024, 0, 1) : new Date(2023, 11, 31)
  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(base.getFullYear(), base.getMonth(), base.getDate() + index)
    return date.toLocaleDateString(localeFor(lang), { weekday: 'short' })
  })
}

// ---------------------------------------------------------------------------
// Dates
// ---------------------------------------------------------------------------

export function parseUtc(value) {
  if (!value) return null
  if (value instanceof Date) return value
  const hasZone = /(Z|[+-]\d{2}:?\d{2})$/.test(value)
  const date = new Date(hasZone ? value : `${value}Z`)
  return Number.isNaN(date.getTime()) ? null : date
}

export function startOfDay(date) {
  const copy = new Date(date)
  copy.setHours(0, 0, 0, 0)
  return copy
}

export function endOfDay(date) {
  const copy = new Date(date)
  copy.setHours(23, 59, 59, 999)
  return copy
}

export function addDays(date, days) {
  const copy = new Date(date)
  copy.setDate(copy.getDate() + days)
  return copy
}

export function addMonths(date, months) {
  const copy = new Date(date)
  copy.setDate(1)
  copy.setMonth(copy.getMonth() + months)
  return copy
}

export function startOfMonth(date) {
  return new Date(date.getFullYear(), date.getMonth(), 1)
}

export function endOfMonth(date) {
  return new Date(date.getFullYear(), date.getMonth() + 1, 0, 23, 59, 59, 999)
}

export function startOfWeek(date, mondayFirst = true) {
  const day = date.getDay()
  const diff = mondayFirst ? (day + 6) % 7 : day
  return startOfDay(addDays(date, -diff))
}

export function sameDay(a, b) {
  return (
    a && b &&
    a.getFullYear() === b.getFullYear() &&
    a.getMonth() === b.getMonth() &&
    a.getDate() === b.getDate()
  )
}

export function sameMonth(a, b) {
  return a && b && a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth()
}

export function dayKey(date) {
  if (!date) return ''
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

export function monthMatrix(year, month, mondayFirst = true) {
  const first = new Date(year, month, 1)
  const offset = mondayFirst ? (first.getDay() + 6) % 7 : first.getDay()
  const daysInMonth = new Date(year, month + 1, 0).getDate()
  const cells = Math.ceil((offset + daysInMonth) / 7) * 7
  const start = addDays(first, -offset)
  return Array.from({ length: cells }, (_, index) => addDays(start, index))
}

export function fmtMonthYear(date) {
  return date.toLocaleDateString(localeFor(), { month: 'long', year: 'numeric' })
}

export function fmtDayLong(date) {
  return date.toLocaleDateString(localeFor(), { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
}

export function fmtDayShort(date) {
  return date.toLocaleDateString(localeFor(), { weekday: 'short', day: 'numeric', month: 'short' })
}

export function fmtTime(date) {
  if (!date) return ''
  return date.toLocaleTimeString(localeFor(), { hour: '2-digit', minute: '2-digit' })
}

export function fmtTimeRange(start, minutes = 60) {
  if (!start) return ''
  const end = new Date(start.getTime() + (minutes || 60) * 60000)
  return `${fmtTime(start)} – ${fmtTime(end)}`
}

export function relativeDayLabel(date) {
  if (!date) return ''
  const lang = getLang()
  const today = startOfDay(new Date())
  const target = startOfDay(date)
  const diff = Math.round((target - today) / 86400000)
  if (diff === 0) return lang === 'ar' ? 'اليوم' : lang === 'fr' ? 'Aujourd’hui' : 'Today'
  if (diff === 1) return lang === 'ar' ? 'غدًا' : lang === 'fr' ? 'Demain' : 'Tomorrow'
  if (diff === -1) return lang === 'ar' ? 'أمس' : lang === 'fr' ? 'Hier' : 'Yesterday'
  if (diff > 1 && diff < 7) return date.toLocaleDateString(localeFor(lang), { weekday: 'long' })
  return date.toLocaleDateString(localeFor(lang), { day: 'numeric', month: 'short', year: 'numeric' })
}

export function relativeGap(date) {
  if (!date) return ''
  const lang = getLang()
  const diffMin = Math.round((date.getTime() - Date.now()) / 60000)
  const plural = (n, one, two, few, many) => (n === 1 ? one : n === 2 ? two : n <= 10 ? few : many)
  if (diffMin < -1440) {
    const days = Math.round(Math.abs(diffMin) / 1440)
    if (lang === 'ar') return `منذ ${plural(days, 'يوم', 'يومين', `${days} أيام`, `${days} يومًا`)}`
    if (lang === 'fr') return `il y a ${days} j`
    return `${days} d ago`
  }
  if (diffMin < -60) {
    const hours = Math.round(Math.abs(diffMin) / 60)
    if (lang === 'ar') return `منذ ${plural(hours, 'ساعة', 'ساعتين', `${hours} ساعات`, `${hours} ساعة`)}`
    if (lang === 'fr') return `il y a ${hours} h`
    return `${hours} h ago`
  }
  if (diffMin < -1) {
    const mins = Math.abs(diffMin)
    if (lang === 'ar') return `منذ ${plural(mins, 'دقيقة', 'دقيقتين', `${mins} دقائق`, `${mins} دقيقة`)}`
    if (lang === 'fr') return `il y a ${mins} min`
    return `${mins} min ago`
  }
  if (diffMin <= 1) return lang === 'ar' ? 'يبدأ الآن' : lang === 'fr' ? 'commence maintenant' : 'starting now'
  if (diffMin < 60) {
    if (lang === 'ar') return `خلال ${plural(diffMin, 'دقيقة', 'دقيقتين', `${diffMin} دقائق`, `${diffMin} دقيقة`)}`
    if (lang === 'fr') return `dans ${diffMin} min`
    return `in ${diffMin} min`
  }
  if (diffMin < 1440) {
    const hours = Math.floor(diffMin / 60)
    const mins = diffMin % 60
    if (lang === 'ar') {
      const h = plural(hours, 'ساعة', 'ساعتين', `${hours} ساعات`, `${hours} ساعة`)
      return `خلال ${h}${mins ? ` و${mins} دقيقة` : ''}`
    }
    if (lang === 'fr') return `dans ${hours} h${mins ? ` ${mins} min` : ''}`
    return `in ${hours} h${mins ? ` ${mins} min` : ''}`
  }
  const days = Math.floor(diffMin / 1440)
  const hours = Math.floor((diffMin % 1440) / 60)
  if (lang === 'ar') {
    const d = plural(days, 'يوم', 'يومين', `${days} أيام`, `${days} يومًا`)
    return `خلال ${d}${hours ? ` و${hours} ساعة` : ''}`
  }
  if (lang === 'fr') return `dans ${days} j${hours ? ` ${hours} h` : ''}`
  return `in ${days} d${hours ? ` ${hours} h` : ''}`
}

export function humanDuration(minutes) {
  const lang = getLang()
  const value = Number(minutes) || 0
  if (value < 60) return lang === 'ar' ? `${value} دقيقة` : lang === 'fr' ? `${value} min` : `${value} min`
  const hours = Math.floor(value / 60)
  const rest = value % 60
  if (lang === 'ar') return `${hours} س${rest ? ` ${rest} د` : ''}`
  return `${hours} h${rest ? ` ${rest} min` : ''}`
}

export function toDatetimeLocal(date) {
  if (!date) return ''
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  const hh = String(date.getHours()).padStart(2, '0')
  const mm = String(date.getMinutes()).padStart(2, '0')
  return `${y}-${m}-${d}T${hh}:${mm}`
}

export function fromLocalInput(dateText, timeText) {
  if (!dateText) return null
  const time = timeText || '09:00'
  const date = new Date(`${dateText}T${time}:00`)
  return Number.isNaN(date.getTime()) ? null : date
}

export function withAlpha(hex, alpha = '18') {
  if (!hex || !hex.startsWith('#')) return `rgba(71, 85, 105, 0.1)`
  return `${hex}${alpha}`
}

export function groupEventsByDay(events) {
  const groups = new Map()
  events.forEach((event) => {
    const start = parseUtc(event.starts_at)
    if (!start) return
    const key = dayKey(start)
    if (!groups.has(key)) groups.set(key, { key, date: startOfDay(start), events: [] })
    groups.get(key).events.push(event)
  })
  return Array.from(groups.values()).sort((a, b) => a.date - b.date)
}

export function eventsOnDay(events, date) {
  return events
    .filter((event) => sameDay(parseUtc(event.starts_at), date))
    .sort((a, b) => parseUtc(a.starts_at) - parseUtc(b.starts_at))
}

export function overlaps(aStart, aMinutes, bStart, bMinutes) {
  if (!aStart || !bStart) return false
  const aEnd = aStart.getTime() + (aMinutes || 60) * 60000
  const bEnd = bStart.getTime() + (bMinutes || 60) * 60000
  return aStart.getTime() < bEnd && bStart.getTime() < aEnd
}
