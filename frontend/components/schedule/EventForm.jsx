'use client'

import { useEffect, useMemo, useState } from 'react'
import {
  AlertTriangle,
  BellRing,
  CalendarDays,
  CheckCircle2,
  Clock,
  Gavel,
  Loader2,
  MapPin,
  Save,
  Trash2,
  User,
  X,
} from 'lucide-react'
import { api } from '@/lib/api'
import {
  CATEGORIES,
  CATEGORY_MAP,
  EVENT_TYPES,
  PRIORITIES,
  REMINDER_OPTIONS,
  STATUSES,
  fmtTime,
  fromLocalInput,
  humanDuration,
  overlaps,
  parseUtc,
  toDatetimeLocal,
  withAlpha,
} from '@/lib/schedule'

const inputClass =
  'w-full px-3 py-2 border border-primary-200 rounded-lg text-sm text-primary-900 placeholder:text-primary-300 focus:ring-2 focus:ring-primary-600 focus:border-primary-600 outline-none bg-white'
const labelClass = 'block text-[11px] font-semibold uppercase tracking-wide text-primary-500 mb-1'

function blankForm(defaultDate, defaultReminder) {
  const base = defaultDate ? new Date(defaultDate) : new Date()
  if (defaultDate) {
    base.setHours(9, 0, 0, 0)
  } else {
    base.setMinutes(0, 0, 0)
    base.setHours(base.getHours() + 1)
  }
  const local = toDatetimeLocal(base)
  return {
    title: '',
    case_number: '',
    category: 'other',
    event_type: 'hearing',
    court: '',
    room: '',
    client_name: '',
    location: '',
    date: local.slice(0, 10),
    time: local.slice(11, 16),
    duration_minutes: 60,
    status: 'scheduled',
    priority: 'normal',
    reminder_minutes: defaultReminder ?? 60,
    notes: '',
    outcome: '',
  }
}

function formFromEvent(event) {
  const start = parseUtc(event.starts_at)
  const local = start ? toDatetimeLocal(start) : toDatetimeLocal(new Date())
  return {
    title: event.title || '',
    case_number: event.case_number || '',
    category: event.category || 'other',
    event_type: event.event_type || 'hearing',
    court: event.court || '',
    room: event.room || '',
    client_name: event.client_name || '',
    location: event.location || '',
    date: local.slice(0, 10),
    time: local.slice(11, 16),
    duration_minutes: event.duration_minutes || 60,
    status: event.status || 'scheduled',
    priority: event.priority || 'normal',
    reminder_minutes: event.reminder_minutes ?? 60,
    notes: event.notes || '',
    outcome: event.outcome || '',
  }
}

export default function EventForm({
  open,
  event,
  defaultDate,
  events = [],
  defaultReminder = 60,
  onClose,
  onSaved,
  onDeleted,
}) {
  const [form, setForm] = useState(() => blankForm(defaultDate, defaultReminder))
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!open) return
    setError('')
    setForm(event ? formFromEvent(event) : blankForm(defaultDate, defaultReminder))
  }, [open, event, defaultDate, defaultReminder])

  useEffect(() => {
    if (!open) return undefined
    const onKey = (e) => {
      if (e.key === 'Escape') onClose?.()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onClose])

  const start = useMemo(() => fromLocalInput(form.date, form.time), [form.date, form.time])

  const conflicts = useMemo(() => {
    if (!start) return []
    return events.filter(
      (other) =>
        other.id !== event?.id &&
        other.status !== 'cancelled' &&
        overlaps(start, Number(form.duration_minutes), parseUtc(other.starts_at), other.duration_minutes)
    )
  }, [start, form.duration_minutes, events, event])

  if (!open) return null

  const update = (field, value) => setForm((current) => ({ ...current, [field]: value }))

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    const title = form.title.trim()
    if (title.length < 2) {
      setError('Give the case a title of at least 2 characters.')
      return
    }
    if (!start) {
      setError('Choose a valid date and time.')
      return
    }
    const payload = {
      title,
      case_number: form.case_number.trim(),
      category: form.category,
      event_type: form.event_type,
      court: form.court.trim(),
      room: form.room.trim(),
      client_name: form.client_name.trim(),
      location: form.location.trim(),
      starts_at: start.toISOString(),
      duration_minutes: Number(form.duration_minutes) || 60,
      status: form.status,
      priority: form.priority,
      reminder_minutes: Number(form.reminder_minutes),
      notes: form.notes.trim(),
      outcome: form.outcome.trim(),
    }
    setSaving(true)
    try {
      const data = event
        ? await api(`/api/schedule/events/${event.id}`, { method: 'PUT', body: payload })
        : await api('/api/schedule/events', { method: 'POST', body: payload })
      onSaved?.(data.event)
    } catch (err) {
      setError(err.message || 'Could not save this item.')
    } finally {
      setSaving(false)
    }
  }

  const remove = async () => {
    if (!event) return
    if (!window.confirm(`Remove “${event.title}” from your schedule?`)) return
    setDeleting(true)
    setError('')
    try {
      await api(`/api/schedule/events/${event.id}`, { method: 'DELETE' })
      onDeleted?.(event)
    } catch (err) {
      setError(err.message || 'Could not delete this item.')
      setDeleting(false)
    }
  }

  const selectedCategory = CATEGORY_MAP[form.category] || CATEGORY_MAP.other
  const reminderLabel = REMINDER_OPTIONS.find((option) => option.id === Number(form.reminder_minutes))?.label

  return (
    <div className="fixed inset-0 z-[120] bg-primary-950/60 backdrop-blur-sm overflow-y-auto">
      <div className="min-h-full flex items-start justify-center p-4">
        <form
          onSubmit={submit}
          className="w-full max-w-3xl my-6 bg-white rounded-2xl shadow-2xl border border-primary-100 overflow-hidden"
        >
          <div className="flex items-start justify-between gap-4 px-6 py-4 border-b border-primary-100 bg-primary-50/50">
            <div className="flex items-center gap-3">
              <span className="w-10 h-10 rounded-xl bg-primary-800 text-accent-400 flex items-center justify-center shadow-lg shadow-primary-800/20">
                <CalendarDays className="w-5 h-5" />
              </span>
              <div>
                <h2 className="text-lg font-serif font-bold text-primary-900">
                  {event ? 'Edit schedule item' : 'Add to your case schedule'}
                </h2>
                <p className="text-xs text-primary-500">
                  {event ? 'Update the details, status or reminder for this item.' : 'Hearings, filings, deadlines and client meetings — private to you.'}
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={onClose}
              className="p-2 rounded-lg text-primary-400 hover:text-primary-800 hover:bg-white transition-colors"
              aria-label="Close"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <div className="px-6 py-5 space-y-5 max-h-[calc(100vh-13rem)] overflow-y-auto">
            {error && (
              <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <div>
              <label className={labelClass} htmlFor="event-title">Case title *</label>
              <input
                id="event-title"
                autoFocus
                className={inputClass}
                placeholder="e.g. Benali v. Atlas Logistics — wrongful dismissal"
                value={form.title}
                onChange={(e) => update('title', e.target.value)}
                maxLength={200}
              />
            </div>

            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className={labelClass} htmlFor="event-number">Case number</label>
                <input
                  id="event-number"
                  className={inputClass}
                  placeholder="2026/LAB/118"
                  value={form.case_number}
                  onChange={(e) => update('case_number', e.target.value)}
                  maxLength={120}
                />
              </div>
              <div>
                <label className={labelClass} htmlFor="event-client">Client</label>
                <div className="relative">
                  <User className="w-4 h-4 text-primary-300 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    id="event-client"
                    className={`${inputClass} pl-9`}
                    placeholder="Client name"
                    value={form.client_name}
                    onChange={(e) => update('client_name', e.target.value)}
                    maxLength={150}
                  />
                </div>
              </div>
            </div>

            <div>
              <span className={labelClass}>Case category</span>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-1.5">
                {CATEGORIES.map((category) => {
                  const selected = form.category === category.id
                  return (
                    <button
                      key={category.id}
                      type="button"
                      onClick={() => update('category', category.id)}
                      className={`flex items-center gap-2 rounded-lg border px-2.5 py-2 text-xs text-left transition-all ${
                        selected ? 'font-semibold shadow-sm' : 'border-primary-100 text-primary-600 hover:border-primary-200 hover:bg-primary-50/50'
                      }`}
                      style={selected ? { borderColor: category.color, backgroundColor: withAlpha(category.color, '12'), color: category.color } : undefined}
                    >
                      <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: category.color }} />
                      <span className="truncate">{category.short}</span>
                    </button>
                  )
                })}
              </div>
            </div>

            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className={labelClass} htmlFor="event-type">Type of item</label>
                <select id="event-type" className={inputClass} value={form.event_type} onChange={(e) => update('event_type', e.target.value)}>
                  {EVENT_TYPES.map((type) => (
                    <option key={type.id} value={type.id}>{type.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <span className={labelClass}>Priority</span>
                <div className="flex rounded-lg border border-primary-200 p-0.5 bg-primary-50/50">
                  {PRIORITIES.map((priority) => {
                    const selected = form.priority === priority.id
                    return (
                      <button
                        key={priority.id}
                        type="button"
                        onClick={() => update('priority', priority.id)}
                        className={`flex-1 rounded-md px-2 py-1.5 text-[11px] font-medium transition-all ${
                          selected ? 'bg-white shadow-sm' : 'text-primary-500 hover:text-primary-800'
                        }`}
                        style={selected ? { color: priority.color } : undefined}
                      >
                        {priority.label}
                      </button>
                    )
                  })}
                </div>
              </div>
            </div>

            <div className="rounded-xl border border-primary-100 bg-primary-50/40 p-3">
              <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
                <div>
                  <label className={labelClass} htmlFor="event-date">Date *</label>
                  <input id="event-date" type="date" className={inputClass} value={form.date} onChange={(e) => update('date', e.target.value)} required />
                </div>
                <div>
                  <label className={labelClass} htmlFor="event-time">Start time *</label>
                  <input id="event-time" type="time" className={inputClass} value={form.time} onChange={(e) => update('time', e.target.value)} required />
                </div>
                <div>
                  <label className={labelClass} htmlFor="event-duration">Duration</label>
                  <div className="relative">
                    <input
                      id="event-duration"
                      type="number"
                      min={5}
                      max={1440}
                      step={5}
                      className={`${inputClass} pr-10`}
                      value={form.duration_minutes}
                      onChange={(e) => update('duration_minutes', e.target.value)}
                    />
                    <span className="absolute right-3 top-1/2 -translate-y-1/2 text-[10px] text-primary-400">min</span>
                  </div>
                  <p className="text-[10px] text-primary-400 mt-1">{humanDuration(form.duration_minutes)}</p>
                </div>
                <div>
                  <label className={labelClass} htmlFor="event-reminder">Reminder</label>
                  <select
                    id="event-reminder"
                    className={inputClass}
                    value={form.reminder_minutes}
                    onChange={(e) => update('reminder_minutes', Number(e.target.value))}
                  >
                    {REMINDER_OPTIONS.map((option) => (
                      <option key={option.id} value={option.id}>{option.label}</option>
                    ))}
                  </select>
                  <p className="text-[10px] text-primary-400 mt-1 flex items-center gap-1">
                    <BellRing className="w-3 h-3" /> {reminderLabel}
                  </p>
                </div>
              </div>

              {start && (
                <p className="text-[11px] text-primary-500 mt-2 flex items-center gap-1.5">
                  <Clock className="w-3 h-3 text-primary-300" />
                  {start.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })} at {fmtTime(start)}
                </p>
              )}
            </div>

            {conflicts.length > 0 && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2.5">
                <p className="text-xs font-semibold text-amber-800 flex items-center gap-1.5">
                  <AlertTriangle className="w-4 h-4" />
                  This overlaps with {conflicts.length} other {conflicts.length === 1 ? 'item' : 'items'} on your schedule
                </p>
                <ul className="mt-1.5 space-y-0.5">
                  {conflicts.slice(0, 4).map((other) => (
                    <li key={other.id} className="text-[11px] text-amber-800/90">
                      · {fmtTime(parseUtc(other.starts_at))} — <span data-no-translate>{other.title}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className={labelClass} htmlFor="event-court">Court / tribunal</label>
                <div className="relative">
                  <Gavel className="w-4 h-4 text-primary-300 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    id="event-court"
                    className={`${inputClass} pl-9`}
                    placeholder="Court of Algiers"
                    value={form.court}
                    onChange={(e) => update('court', e.target.value)}
                    maxLength={200}
                  />
                </div>
              </div>
              <div>
                <label className={labelClass} htmlFor="event-room">Room / chamber</label>
                <input
                  id="event-room"
                  className={inputClass}
                  placeholder="Room 4"
                  value={form.room}
                  onChange={(e) => update('room', e.target.value)}
                  maxLength={80}
                />
              </div>
            </div>

            <div>
              <label className={labelClass} htmlFor="event-location">Address / location</label>
              <div className="relative">
                <MapPin className="w-4 h-4 text-primary-300 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  id="event-location"
                  className={`${inputClass} pl-9`}
                  placeholder="Street, city"
                  value={form.location}
                  onChange={(e) => update('location', e.target.value)}
                  maxLength={300}
                />
              </div>
            </div>

            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className={labelClass} htmlFor="event-status">Status</label>
                <select id="event-status" className={inputClass} value={form.status} onChange={(e) => update('status', e.target.value)}>
                  {STATUSES.map((status) => (
                    <option key={status.id} value={status.id}>{status.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className={labelClass} htmlFor="event-notes">Notes</label>
                <input
                  id="event-notes"
                  className={inputClass}
                  placeholder="Documents to bring, hearing notes…"
                  value={form.notes}
                  onChange={(e) => update('notes', e.target.value)}
                  maxLength={4000}
                />
              </div>
            </div>

            {(form.status === 'completed' || form.status === 'adjourned') && (
              <div>
                <label className={labelClass} htmlFor="event-outcome">
                  {form.status === 'completed' ? 'Outcome / decision' : 'Reason for adjournment'}
                </label>
                <textarea
                  id="event-outcome"
                  className={`${inputClass} min-h-[70px] resize-y`}
                  placeholder={form.status === 'completed' ? 'What did the court decide?' : 'Why was the hearing adjourned?'}
                  value={form.outcome}
                  onChange={(e) => update('outcome', e.target.value)}
                  maxLength={2000}
                />
              </div>
            )}

            <div className="flex items-start gap-2 rounded-lg bg-primary-50 px-3 py-2 text-[11px] text-primary-500">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
              <span>
                {Number(form.reminder_minutes) >= 0
                  ? `Ostade will warn you ${reminderLabel?.toLowerCase()} with an in-app alert and a desktop notification while the app is running.`
                  : 'No reminder for this item. You can still see it on the calendar.'}
              </span>
            </div>

            <div className="flex items-center gap-2 text-[10px] text-primary-300">
              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: selectedCategory.color }} />
              Saved privately on this device under your account.
            </div>
          </div>

          <div className="flex items-center justify-between gap-3 px-6 py-4 border-t border-primary-100 bg-primary-50/40">
            <div>
              {event && (
                <button
                  type="button"
                  onClick={remove}
                  disabled={deleting || saving}
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-red-600 hover:text-red-700 px-2.5 py-2 rounded-lg hover:bg-red-50 transition-colors disabled:opacity-50"
                >
                  {deleting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Trash2 className="w-4 h-4" />}
                  Delete
                </button>
              )}
            </div>
            <div className="flex items-center gap-2">
              <button type="button" onClick={onClose} className="btn-ghost text-sm py-2">Cancel</button>
              <button type="submit" disabled={saving} className="btn-primary text-sm py-2 inline-flex items-center gap-2 disabled:opacity-60">
                {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                {event ? 'Save changes' : 'Add to schedule'}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  )
}
