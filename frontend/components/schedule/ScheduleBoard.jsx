'use client'

import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import {
  AlertTriangle,
  ArrowRight,
  BellRing,
  CalendarClock,
  CalendarDays,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Download,
  Inbox,
  Loader2,
  Plus,
  Search,
  Settings2,
} from 'lucide-react'
import { api, downloadFile, getStoredUser, getToken } from '@/lib/api'
import {
  CATEGORIES,
  CATEGORY_MAP,
  DEFAULT_SETTINGS,
  STATUSES,
  STATUS_MAP,
  addDays,
  addMonths,
  endOfDay,
  endOfMonth,
  eventsOnDay,
  fmtDayLong,
  fmtMonthYear,
  fmtTime,
  parseUtc,
  relativeDayLabel,
  relativeGap,
  startOfDay,
  startOfMonth,
  withAlpha,
} from '@/lib/schedule'
import AgendaList from '@/components/schedule/AgendaList'
import EventForm from '@/components/schedule/EventForm'
import MonthGrid from '@/components/schedule/MonthGrid'
import NotificationSettings from '@/components/schedule/NotificationSettings'

function StatCard({ icon: Icon, label, value, hint, tone = 'primary' }) {
  const tones = {
    primary: 'bg-primary-50 text-primary-700',
    accent: 'bg-accent-50 text-accent-700',
    danger: 'bg-red-50 text-red-600',
    emerald: 'bg-emerald-50 text-emerald-600',
  }
  return (
    <div className="bg-white rounded-xl border border-primary-100 p-4 flex items-start gap-3">
      <span className={`w-9 h-9 rounded-lg flex items-center justify-center shrink-0 ${tones[tone]}`}>
        <Icon className="w-4 h-4" />
      </span>
      <div className="min-w-0">
        <p className="text-xl font-semibold text-primary-900 leading-none">{value}</p>
        <p className="text-[10px] uppercase tracking-wide text-primary-400 mt-1.5">{label}</p>
        <p className="text-[10px] text-primary-300 mt-0.5">{hint}</p>
      </div>
    </div>
  )
}

export default function ScheduleBoard() {
  const router = useRouter()
  const [user, setUser] = useState(null)
  const [view, setView] = useState('month')
  const [cursor, setCursor] = useState(() => startOfMonth(new Date()))
  const [selectedDay, setSelectedDay] = useState(() => startOfDay(new Date()))
  const [events, setEvents] = useState([])
  const [summary, setSummary] = useState(null)
  const [settings, setSettings] = useState(DEFAULT_SETTINGS)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [query, setQuery] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')
  const [formOpen, setFormOpen] = useState(false)
  const [editing, setEditing] = useState(null)
  const [formDate, setFormDate] = useState(null)
  const [settingsOpen, setSettingsOpen] = useState(false)

  const deepLinkDone = useRef(false)

  useEffect(() => {
    if (!getToken()) {
      router.replace('/login')
      return
    }
    const current = getStoredUser()
    if (!current || current.role === 'guest') {
      router.replace('/feed')
      return
    }
    setUser(current)
  }, [router])

  const load = useCallback(async () => {
    if (!getToken()) return
    setLoading(true)
    setError('')
    try {
      let start
      let end
      if (view === 'month') {
        start = startOfDay(addDays(startOfMonth(cursor), -7))
        end = endOfDay(addDays(endOfMonth(cursor), 7))
      } else {
        start = startOfDay(addDays(new Date(), -30))
        end = endOfDay(addDays(new Date(), 365))
      }
      const params = new URLSearchParams({ start: start.toISOString(), end: end.toISOString() })
      const data = await api(`/api/schedule/events?${params.toString()}`)
      setEvents(data.events || [])
      const stats = await api(`/api/schedule/summary?tz_offset=${new Date().getTimezoneOffset()}`)
      setSummary(stats)
    } catch (err) {
      setError(err.message || 'Could not load your schedule.')
    } finally {
      setLoading(false)
    }
  }, [view, cursor])

  useEffect(() => {
    if (!user) return
    load()
  }, [user, load])

  useEffect(() => {
    if (!user) return
    api('/api/schedule/settings')
      .then((data) => setSettings({ ...DEFAULT_SETTINGS, ...(data.settings || {}) }))
      .catch(() => {})
  }, [user])

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase()
    return events.filter((event) => {
      if (categoryFilter !== 'all' && event.category !== categoryFilter) return false
      if (statusFilter !== 'all' && event.status !== statusFilter) return false
      if (!needle) return true
      const haystack = [
        event.title,
        event.case_number,
        event.client_name,
        event.court,
        event.location,
        event.notes,
        event.category_label,
        event.event_type_label,
      ]
        .join(' ')
        .toLowerCase()
      return haystack.includes(needle)
    })
  }, [events, categoryFilter, statusFilter, query])

  const selectedEvents = useMemo(() => eventsOnDay(filtered, selectedDay), [filtered, selectedDay])

  const upcoming = useMemo(() => {
    const now = Date.now()
    return events
      .filter((event) => event.status === 'scheduled' && parseUtc(event.starts_at)?.getTime() >= now)
      .sort((a, b) => parseUtc(a.starts_at) - parseUtc(b.starts_at))
      .slice(0, 5)
  }, [events])

  const conflictCount = useMemo(
    () => filtered.filter((event) => (event.conflicts || []).length > 0 && event.status === 'scheduled').length,
    [filtered]
  )

  const categoryCounts = useMemo(() => {
    const counts = {}
    events.forEach((event) => {
      if (event.status !== 'scheduled') return
      counts[event.category] = (counts[event.category] || 0) + 1
    })
    return counts
  }, [events])

  // Open an item by id: from the URL on first load, or from the bell/toast
  // while the board is already mounted (query-only navigation does not
  // re-render the page, so we also listen for a custom event).
  const openById = useCallback(
    (id) => {
      if (id === null || id === undefined) return
      const found = events.find((event) => String(event.id) === String(id))
      if (found) {
        setEditing(found)
        setFormDate(null)
        setFormOpen(true)
        return
      }
      api(`/api/schedule/events/${id}`)
        .then((data) => {
          if (data?.event) {
            setEditing(data.event)
            setFormDate(null)
            setFormOpen(true)
          }
        })
        .catch(() => {})
    },
    [events]
  )

  useEffect(() => {
    const onOpenItem = (event) => openById(event.detail?.id)
    const onOpenSettings = () => setSettingsOpen(true)
    window.addEventListener('mizan-open-schedule-item', onOpenItem)
    window.addEventListener('mizan-open-schedule-settings', onOpenSettings)
    return () => {
      window.removeEventListener('mizan-open-schedule-item', onOpenItem)
      window.removeEventListener('mizan-open-schedule-settings', onOpenSettings)
    }
  }, [openById])

  // Deep links from a notification: /schedule?event=<id> or ?settings=1
  useEffect(() => {
    if (!user || loading || deepLinkDone.current) return
    const params = new URLSearchParams(window.location.search)
    if (params.get('settings') === '1') {
      setSettingsOpen(true)
      deepLinkDone.current = true
      return
    }
    const id = params.get('event')
    if (!id) return
    deepLinkDone.current = true
    openById(id)
  }, [user, loading, openById])

  const refresh = useCallback(() => {
    load()
    window.dispatchEvent(new Event('mizan-schedule-refresh'))
  }, [load])

  const openNew = (date) => {
    setEditing(null)
    setFormDate(date || selectedDay || new Date())
    setFormOpen(true)
  }

  const openEvent = (event) => {
    setEditing(event)
    setFormOpen(true)
  }

  const closeForm = () => {
    setFormOpen(false)
    setEditing(null)
  }

  const onSaved = () => {
    closeForm()
    refresh()
  }

  const onDeleted = () => {
    closeForm()
    refresh()
  }

  const exportCalendar = async () => {
    try {
      await downloadFile('/api/schedule/export.ics', 'ostade-case-schedule.ics')
    } catch (err) {
      setError(err.message || 'Could not export the calendar.')
    }
  }

  const goToday = () => {
    setCursor(startOfMonth(new Date()))
    setSelectedDay(startOfDay(new Date()))
  }

  if (!user) {
    return (
      <div className="min-h-screen flex items-center justify-center text-primary-400">
        <Loader2 className="w-5 h-5 animate-spin mr-2" /> Opening your case schedule…
      </div>
    )
  }

  const stats = [
    { label: 'Today', value: summary?.today ?? '—', hint: 'hearings on your docket', icon: CalendarDays, tone: 'primary' },
    { label: 'Next 7 days', value: summary?.next_7_days ?? '—', hint: 'hearings & deadlines', icon: CalendarClock, tone: 'accent' },
    { label: 'Overdue', value: summary?.overdue ?? '—', hint: 'need follow-up', icon: AlertTriangle, tone: summary?.overdue > 0 ? 'danger' : 'primary' },
    { label: 'Completed', value: summary?.completed_this_month ?? '—', hint: 'this month', icon: CheckCircle2, tone: 'emerald' },
  ]

  return (
    <div className="bg-gradient-hero min-h-screen py-8">
      <div className="container mx-auto px-4 max-w-7xl">
        <div className="relative bg-white rounded-2xl border border-primary-100 p-6 mb-5 overflow-hidden">
          <div className="absolute inset-y-0 right-0 w-1/2 bg-gradient-glow pointer-events-none" />
          <div className="relative flex flex-wrap items-start justify-between gap-4">
            <div className="flex items-start gap-4">
              <span className="w-14 h-14 rounded-2xl bg-primary-800 text-accent-400 flex items-center justify-center shadow-lg shadow-primary-800/25">
                <CalendarDays className="w-6 h-6" />
              </span>
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="text-2xl font-serif font-bold text-primary-900">Case Schedule</h1>
                  <span className="text-[10px] uppercase tracking-wide bg-accent-50 text-accent-700 px-2 py-0.5 rounded-full font-semibold">
                    Private docket
                  </span>
                </div>
                <p className="text-sm text-primary-500 mt-1 max-w-xl">
                  Plan hearings, filings and deadlines by practice area. {user.full_name} · only you can see this schedule.
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button type="button" onClick={exportCalendar} className="btn-secondary text-sm py-2 inline-flex items-center gap-2">
                <Download className="w-4 h-4" /> Export .ics
              </button>
              <button
                type="button"
                onClick={() => setSettingsOpen(true)}
                className="btn-ghost text-sm py-2 inline-flex items-center gap-2"
                title="Notification settings"
              >
                <Settings2 className="w-4 h-4" /> Reminders
              </button>
              <button type="button" onClick={() => openNew(selectedDay)} className="btn-primary text-sm py-2 inline-flex items-center gap-2">
                <Plus className="w-4 h-4" /> New hearing
              </button>
            </div>
          </div>

          {conflictCount > 0 && (
            <div className="relative mt-4 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>
                {`${conflictCount} ${conflictCount === 1 ? 'item' : 'items'} overlap in this view. Open an item marked `}
                <span className="font-semibold">Overlap</span> to reschedule it.
              </span>
            </div>
          )}
        </div>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-5">
          {stats.map((stat) => (
            <StatCard key={stat.label} {...stat} />
          ))}
        </div>

        {error && (
          <div className="mb-4 flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span className="flex-1">{error}</span>
            <button type="button" onClick={() => setError('')} className="text-red-400 hover:text-red-700">Dismiss</button>
          </div>
        )}

        <div className="grid lg:grid-cols-[minmax(0,1fr)_320px] gap-5 items-start">
          <div className="min-w-0">
            <div className="bg-white rounded-2xl border border-primary-100 p-3 mb-4 flex flex-wrap items-center gap-2">
              {view === 'month' ? (
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => setCursor(addMonths(cursor, -1))}
                    className="p-2 rounded-lg text-primary-500 hover:bg-primary-50 hover:text-primary-800"
                    aria-label="Previous month"
                  >
                    <ChevronLeft className="w-4 h-4" />
                  </button>
                  <button type="button" onClick={goToday} className="px-3 py-1.5 rounded-lg text-xs font-medium text-primary-600 hover:bg-primary-50">
                    Today
                  </button>
                  <button
                    type="button"
                    onClick={() => setCursor(addMonths(cursor, 1))}
                    className="p-2 rounded-lg text-primary-500 hover:bg-primary-50 hover:text-primary-800"
                    aria-label="Next month"
                  >
                    <ChevronRight className="w-4 h-4" />
                  </button>
                  <h2 className="text-base font-serif font-bold text-primary-900 ml-2 min-w-[150px]">{fmtMonthYear(cursor)}</h2>
                </div>
              ) : (
                <div className="flex items-center gap-2">
                  <h2 className="text-base font-serif font-bold text-primary-900">Agenda</h2>
                  <span className="text-[10px] text-primary-400">last 30 days · next 12 months</span>
                </div>
              )}

              <div className="ml-auto flex flex-wrap items-center gap-2">
                <div className="relative">
                  <Search className="w-3.5 h-3.5 text-primary-300 absolute left-2.5 top-1/2 -translate-y-1/2" />
                  <input
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Search cases, clients, courts…"
                    className="w-[210px] pl-8 pr-2 py-1.5 border border-primary-200 rounded-lg text-xs text-primary-800 placeholder:text-primary-300 outline-none focus:ring-2 focus:ring-primary-600 focus:border-primary-600"
                  />
                </div>
                <select
                  value={categoryFilter}
                  onChange={(e) => setCategoryFilter(e.target.value)}
                  className="px-2 py-1.5 border border-primary-200 rounded-lg text-xs text-primary-700 outline-none focus:ring-2 focus:ring-primary-600"
                  aria-label="Filter by category"
                >
                  <option value="all">All categories</option>
                  {CATEGORIES.map((category) => (
                    <option key={category.id} value={category.id}>{category.short}</option>
                  ))}
                </select>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="px-2 py-1.5 border border-primary-200 rounded-lg text-xs text-primary-700 outline-none focus:ring-2 focus:ring-primary-600"
                  aria-label="Filter by status"
                >
                  <option value="all">Any status</option>
                  {STATUSES.map((status) => (
                    <option key={status.id} value={status.id}>{status.label}</option>
                  ))}
                </select>
                <div className="flex rounded-lg border border-primary-200 p-0.5 bg-primary-50/60">
                  {[
                    { id: 'month', label: 'Month' },
                    { id: 'agenda', label: 'Agenda' },
                  ].map((option) => (
                    <button
                      key={option.id}
                      type="button"
                      onClick={() => setView(option.id)}
                      className={`px-2.5 py-1 rounded-md text-[11px] font-medium transition-all ${
                        view === option.id ? 'bg-white text-primary-900 shadow-sm' : 'text-primary-500 hover:text-primary-800'
                      }`}
                    >
                      {option.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <div className="relative">
              {loading && (
                <div className="absolute inset-0 z-10 bg-white/60 backdrop-blur-[1px] rounded-2xl flex items-start justify-center pt-16">
                  <span className="inline-flex items-center gap-2 text-xs text-primary-500 bg-white px-3 py-2 rounded-lg shadow">
                    <Loader2 className="w-4 h-4 animate-spin" /> Loading schedule…
                  </span>
                </div>
              )}
              {view === 'month' ? (
                <MonthGrid
                  cursor={cursor}
                  events={filtered}
                  selectedDay={selectedDay}
                  mondayFirst={settings.week_starts_monday !== false}
                  onSelectDay={setSelectedDay}
                  onOpenEvent={openEvent}
                  onCreate={openNew}
                />
              ) : (
                <AgendaList events={filtered} onOpenEvent={openEvent} onCreate={openNew} />
              )}
            </div>

            <p className="text-[11px] text-primary-400 mt-3 flex items-center gap-1.5">
              <ArrowRight className="w-3 h-3" />
              Tip: click a day to see its docket, double-click it to add a hearing. Click any item to edit it.
            </p>
          </div>

          <aside className="space-y-4 lg:sticky lg:top-20">
            <div className="bg-white rounded-2xl border border-primary-100 p-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-[10px] uppercase tracking-wide text-primary-400">{relativeDayLabel(selectedDay)}</p>
                  <h3 className="text-sm font-semibold text-primary-900 leading-tight mt-0.5">{fmtDayLong(selectedDay)}</h3>
                </div>
                <button
                  type="button"
                  onClick={() => openNew(selectedDay)}
                  className="p-1.5 rounded-lg bg-primary-50 text-primary-600 hover:bg-primary-100 transition-colors"
                  title="Add to this day"
                >
                  <Plus className="w-4 h-4" />
                </button>
              </div>

              <div className="mt-3 space-y-1.5">
                {selectedEvents.length === 0 ? (
                  <p className="text-xs text-primary-400 py-2">
                    Nothing scheduled. Add a hearing or a filing deadline for this day.
                  </p>
                ) : (
                  selectedEvents.map((event) => {
                    const color = CATEGORY_MAP[event.category]?.color || '#475569'
                    const status = STATUS_MAP[event.status] || STATUS_MAP.scheduled
                    return (
                      <button
                        key={event.id}
                        type="button"
                        onClick={() => openEvent(event)}
                        className="w-full text-left rounded-lg border border-primary-100 hover:border-primary-200 hover:bg-primary-50/40 px-2.5 py-2 transition-colors"
                        style={{ borderLeftWidth: 3, borderLeftColor: color }}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-[11px] font-semibold text-primary-800 tabular-nums">{fmtTime(parseUtc(event.starts_at))}</span>
                          <span className="text-[9px] font-medium px-1.5 py-0.5 rounded-full" style={{ backgroundColor: withAlpha(status.color, '16'), color: status.color }}>
                            {status.label}
                          </span>
                        </div>
                        <p data-no-translate className="text-xs text-primary-700 truncate mt-0.5">{event.title}</p>
                        {event.court && <p data-no-translate className="text-[10px] text-primary-400 truncate">{event.court}</p>}
                      </button>
                    )
                  })
                )}
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-primary-100 p-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-primary-900 flex items-center gap-1.5">
                  <CalendarClock className="w-4 h-4 text-primary-400" /> Upcoming
                </h3>
                <button type="button" onClick={() => setView('agenda')} className="text-[10px] text-primary-500 hover:text-primary-800">
                  View all
                </button>
              </div>
              <div className="mt-2.5 space-y-2">
                {upcoming.length === 0 ? (
                  <p className="text-xs text-primary-400 py-1">No upcoming items.</p>
                ) : (
                  upcoming.map((event) => {
                    const start = parseUtc(event.starts_at)
                    const color = CATEGORY_MAP[event.category]?.color || '#475569'
                    return (
                      <button key={event.id} type="button" onClick={() => openEvent(event)} className="w-full text-left group">
                        <div className="flex items-start gap-2">
                          <span className="w-1.5 h-1.5 rounded-full mt-1.5 shrink-0" style={{ backgroundColor: color }} />
                          <span className="min-w-0 flex-1">
                            <span data-no-translate className="block text-xs font-medium text-primary-800 truncate group-hover:text-primary-950">{event.title}</span>
                            <span className="block text-[10px] text-primary-400">
                              {relativeDayLabel(start)} · {fmtTime(start)} · {relativeGap(start)}
                            </span>
                          </span>
                        </div>
                      </button>
                    )
                  })
                )}
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-primary-100 p-4">
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-sm font-semibold text-primary-900">Practice areas</h3>
                {categoryFilter !== 'all' && (
                  <button type="button" onClick={() => setCategoryFilter('all')} className="text-[10px] text-primary-500 hover:text-primary-800">
                    Clear
                  </button>
                )}
              </div>
              <div className="space-y-1">
                {CATEGORIES.map((category) => {
                  const count = categoryCounts[category.id] || 0
                  const active = categoryFilter === category.id
                  return (
                    <button
                      key={category.id}
                      type="button"
                      onClick={() => setCategoryFilter(active ? 'all' : category.id)}
                      className={`w-full flex items-center gap-2 px-2 py-1 rounded-lg text-left transition-colors ${
                        active ? 'bg-primary-50' : 'hover:bg-primary-50/60'
                      }`}
                    >
                      <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: category.color }} />
                      <span className={`text-[11px] flex-1 truncate ${active ? 'font-semibold text-primary-900' : 'text-primary-600'}`}>{category.short}</span>
                      <span className="text-[10px] text-primary-400 tabular-nums">{count}</span>
                    </button>
                  )
                })}
              </div>
            </div>

            <div className="bg-primary-900 rounded-2xl p-4 text-white">
              <div className="flex items-center gap-2">
                <BellRing className="w-4 h-4 text-accent-400" />
                <h3 className="text-sm font-semibold">Never miss a hearing</h3>
              </div>
              <p className="text-[11px] text-primary-200 mt-1.5 leading-relaxed">
                Reminders are checked every 30 seconds while Ostade is open. Get a bell alert, an in-app toast and a
                Windows notification before each item.
              </p>
              <button
                type="button"
                onClick={() => setSettingsOpen(true)}
                className="mt-3 inline-flex items-center gap-1.5 text-[11px] font-semibold text-accent-300 hover:text-accent-200"
              >
                <Settings2 className="w-3.5 h-3.5" /> Notification settings
              </button>
            </div>

            <div className="bg-white rounded-2xl border border-primary-100 p-4 flex items-start gap-2">
              <Inbox className="w-4 h-4 text-primary-300 shrink-0 mt-0.5" />
              <p className="text-[10px] text-primary-500 leading-relaxed">
                Your docket stays in the local Ostade database on this device. Export an <span className="font-medium">.ics</span> file
                to sync it with Outlook, Google Calendar or your phone.
              </p>
            </div>
          </aside>
        </div>
      </div>

      <EventForm
        open={formOpen}
        event={editing}
        defaultDate={formDate}
        events={events}
        defaultReminder={settings.default_reminder_minutes ?? 60}
        onClose={closeForm}
        onSaved={onSaved}
        onDeleted={onDeleted}
      />

      <NotificationSettings
        open={settingsOpen}
        settings={settings}
        onClose={() => setSettingsOpen(false)}
        onSaved={(next) => {
          setSettings({ ...DEFAULT_SETTINGS, ...(next || {}) })
          setSettingsOpen(false)
          window.dispatchEvent(new Event('mizan-schedule-settings'))
        }}
      />
    </div>
  )
}
