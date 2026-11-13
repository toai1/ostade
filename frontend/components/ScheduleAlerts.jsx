'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import { Bell, BellRing, CalendarDays, CheckCheck, Clock, Settings2, Trash2, X } from 'lucide-react'
import { api, getStoredUser, getToken } from '@/lib/api'
import {
  DEFAULT_SETTINGS,
  fmtTime,
  parseUtc,
  relativeDayLabel,
} from '@/lib/schedule'
import { timeAgo } from '@/lib/ui'

const POLL_MS = 60000

function inQuietHours(settings) {
  if (!settings?.quiet_hours_enabled) return false
  const now = new Date()
  const current = now.getHours() * 60 + now.getMinutes()
  const parse = (value, fallback) => {
    const [h, m] = (value || fallback).split(':').map(Number)
    return (Number.isFinite(h) ? h : 0) * 60 + (Number.isFinite(m) ? m : 0)
  }
  const from = parse(settings.quiet_from, '22:00')
  const to = parse(settings.quiet_to, '07:00')
  return from <= to ? current >= from && current < to : current >= from || current < to
}

function beep() {
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext
    if (!Ctx) return
    const ctx = new Ctx()
    const osc = ctx.createOscillator()
    const gain = ctx.createGain()
    osc.type = 'sine'
    osc.frequency.value = 880
    gain.gain.setValueAtTime(0.0001, ctx.currentTime)
    gain.gain.exponentialRampToValueAtTime(0.07, ctx.currentTime + 0.02)
    gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.35)
    osc.connect(gain)
    gain.connect(ctx.destination)
    osc.start()
    osc.stop(ctx.currentTime + 0.36)
    setTimeout(() => ctx.close().catch(() => {}), 900)
  } catch {}
}

function desktopNotify(notification) {
  const at = parseUtc(notification.event_at)
  const body = `${notification.body}${at ? ` · ${fmtTime(at)}` : ''}`
  try {
    if (window.mizan?.notify) {
      window.mizan.notify({ title: notification.title, body })
      return
    }
    if (typeof Notification === 'undefined') return
    if (Notification.permission === 'granted') {
      new Notification(notification.title, { body })
    } else if (Notification.permission !== 'denied') {
      Notification.requestPermission()
        .then((permission) => {
          if (permission === 'granted') new Notification(notification.title, { body })
        })
        .catch(() => {})
    }
  } catch {}
}

export default function ScheduleAlerts() {
  const router = useRouter()
  const [user, setUser] = useState(null)
  const [items, setItems] = useState([])
  const [unread, setUnread] = useState(0)
  const [open, setOpen] = useState(false)
  const [settings, setSettings] = useState(DEFAULT_SETTINGS)
  const [toasts, setToasts] = useState([])

  const known = useRef(new Set())
  const firstLoad = useRef(true)
  const settingsRef = useRef(DEFAULT_SETTINGS)
  const timers = useRef([])

  useEffect(() => {
    settingsRef.current = settings
  }, [settings])

  useEffect(() => {
    const sync = () => setUser(getToken() ? getStoredUser() : null)
    sync()
    window.addEventListener('mizan-session', sync)
    window.addEventListener('storage', sync)
    return () => {
      window.removeEventListener('mizan-session', sync)
      window.removeEventListener('storage', sync)
    }
  }, [])

  const isLawyer = !!user && user.role !== 'guest'

  const dismissToast = useCallback((id) => {
    setToasts((current) => current.filter((toast) => toast.id !== id))
  }, [])

  const pushToast = useCallback(
    (notification) => {
      const current = settingsRef.current || DEFAULT_SETTINGS
      const quiet = inQuietHours(current)

      if (!quiet && current.in_app_toasts !== false) {
        const toast = {
          id: `${notification.id}-${Date.now()}`,
          event_id: notification.event_id,
          title: notification.title,
          body: notification.body,
          event_at: notification.event_at,
        }
        setToasts((list) => [...list.slice(-2), toast])
        const timer = setTimeout(() => dismissToast(toast.id), 12000)
        timers.current.push(timer)
      }

      if (quiet) return
      if (current.sound) beep()
      if (current.desktop_notifications) desktopNotify(notification)
    },
    [dismissToast]
  )

  const loadSettings = useCallback(async () => {
    if (!getToken()) return
    try {
      const data = await api('/api/schedule/settings')
      setSettings({ ...DEFAULT_SETTINGS, ...(data.settings || {}) })
      settingsRef.current = { ...DEFAULT_SETTINGS, ...(data.settings || {}) }
    } catch {}
  }, [])

  const load = useCallback(async () => {
    if (!getToken()) return
    try {
      const data = await api('/api/schedule/notifications')
      const list = data.notifications || []
      setItems(list)
      setUnread(data.unread || 0)

      const fresh = []
      list.forEach((notification) => {
        if (known.current.has(notification.id)) return
        known.current.add(notification.id)
        if (notification.is_read) return
        if (firstLoad.current) {
          const at = parseUtc(notification.event_at)
          const soon = at && at.getTime() - Date.now() < 24 * 3600 * 1000
          if (soon) fresh.push(notification)
        } else {
          fresh.push(notification)
        }
      })
      firstLoad.current = false
      fresh.slice(0, 3).forEach(pushToast)
    } catch {}
  }, [pushToast])

  useEffect(() => {
    if (!isLawyer) {
      setItems([])
      setUnread(0)
      setToasts([])
      known.current = new Set()
      firstLoad.current = true
      return undefined
    }
    loadSettings()
    load()
    const interval = setInterval(() => {
      if (!document.hidden) load()
    }, POLL_MS)
    const onFocus = () => load()
    const onRefresh = () => {
      loadSettings()
      load()
    }
    window.addEventListener('focus', onFocus)
    window.addEventListener('mizan-schedule-refresh', onRefresh)
    window.addEventListener('mizan-schedule-settings', onRefresh)
    return () => {
      clearInterval(interval)
      window.removeEventListener('focus', onFocus)
      window.removeEventListener('mizan-schedule-refresh', onRefresh)
      window.removeEventListener('mizan-schedule-settings', onRefresh)
    }
  }, [isLawyer, load, loadSettings])

  useEffect(() => {
    const off = window.mizan?.onOpenSchedule?.(() => router.push('/schedule'))
    return () => {
      if (typeof off === 'function') off()
    }
  }, [router])

  useEffect(
    () => () => {
      timers.current.forEach((timer) => clearTimeout(timer))
    },
    []
  )

  const openScheduleItem = useCallback(
    (eventId) => {
      // A query-only router.push does not re-render an already-mounted board,
      // so tell the board directly when we are on it.
      if (window.location.pathname.replace(/\/$/, '') === '/schedule') {
        window.dispatchEvent(new CustomEvent('mizan-open-schedule-item', { detail: { id: eventId } }))
        return
      }
      router.push(eventId ? `/schedule?event=${eventId}` : '/schedule')
    },
    [router]
  )

  if (!isLawyer) return null

  const markRead = async (notification) => {
    if (notification.is_read) return
    setItems((list) => list.map((item) => (item.id === notification.id ? { ...item, is_read: true } : item)))
    setUnread((value) => Math.max(0, value - 1))
    try {
      await api('/api/schedule/notifications/read', { method: 'POST', body: { ids: [notification.id] } })
    } catch {}
  }

  const markAllRead = async () => {
    setItems((list) => list.map((item) => ({ ...item, is_read: true })))
    setUnread(0)
    try {
      await api('/api/schedule/notifications/read', { method: 'POST', body: { all: true } })
    } catch {}
  }

  const clearAll = async () => {
    if (!window.confirm('Clear all schedule reminders? Your hearings stay on the calendar.')) return
    setItems([])
    setUnread(0)
    known.current = new Set()
    try {
      await api('/api/schedule/notifications', { method: 'DELETE' })
    } catch {}
  }

  const openNotification = (notification) => {
    markRead(notification)
    setOpen(false)
    openScheduleItem(notification.event_id)
  }

  const openScheduleSettings = () => {
    setOpen(false)
    if (window.location.pathname.replace(/\/$/, '') === '/schedule') {
      window.dispatchEvent(new Event('mizan-open-schedule-settings'))
      return
    }
    router.push('/schedule?settings=1')
  }

  return (
    <>
      <div className="relative">
        <button
          type="button"
          onClick={() => setOpen((value) => !value)}
          title="Hearing reminders"
          className={`relative p-2 rounded-lg transition-colors ${
            open ? 'bg-primary-50 text-primary-800' : 'text-primary-400 hover:text-primary-800 hover:bg-primary-50'
          }`}
        >
          {unread > 0 ? <BellRing className="w-[18px] h-[18px]" /> : <Bell className="w-[18px] h-[18px]" />}
          {unread > 0 && (
            <span className="absolute -top-0.5 -right-0.5 min-w-[17px] h-[17px] px-1 rounded-full bg-accent-500 text-primary-950 text-[10px] font-bold flex items-center justify-center">
              {unread > 9 ? '9+' : unread}
            </span>
          )}
        </button>

        {open && (
          <>
            <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
            <div className="absolute right-0 mt-2 w-[360px] max-w-[calc(100vw-2rem)] z-50 bg-white rounded-2xl shadow-2xl border border-primary-100 overflow-hidden">
              <div className="flex items-center justify-between gap-2 px-4 py-3 border-b border-primary-100 bg-primary-50/60">
                <div>
                  <p className="text-sm font-semibold text-primary-900">Hearing reminders</p>
                  <p className="text-[10px] text-primary-400">
                    {unread > 0 ? `${unread} unread` : 'All caught up'}
                  </p>
                </div>
                <div className="flex items-center gap-1">
                  <button type="button" onClick={openScheduleSettings} title="Notification settings" className="p-1.5 rounded-lg text-primary-400 hover:text-primary-800 hover:bg-white">
                    <Settings2 className="w-4 h-4" />
                  </button>
                  <button type="button" onClick={markAllRead} title="Mark all read" className="p-1.5 rounded-lg text-primary-400 hover:text-primary-800 hover:bg-white">
                    <CheckCheck className="w-4 h-4" />
                  </button>
                  <button type="button" onClick={clearAll} title="Clear reminders" className="p-1.5 rounded-lg text-primary-400 hover:text-red-600 hover:bg-white">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              <div className="max-h-[60vh] overflow-y-auto">
                {items.length === 0 ? (
                  <div className="px-6 py-10 text-center">
                    <Bell className="w-7 h-7 text-primary-200 mx-auto mb-2" />
                    <p className="text-xs font-medium text-primary-700">No reminders yet</p>
                    <p className="text-[11px] text-primary-400 mt-1">
                      Add a hearing with a reminder and Ostade will warn you here and on your desktop.
                    </p>
                  </div>
                ) : (
                  items.map((notification) => {
                    const at = parseUtc(notification.event_at)
                    return (
                      <button
                        key={notification.id}
                        type="button"
                        onClick={() => openNotification(notification)}
                        className="w-full text-left px-4 py-3 hover:bg-primary-50/60 flex gap-3 border-b border-primary-50 last:border-0 transition-colors"
                      >
                        <span className={`mt-1.5 w-2 h-2 rounded-full shrink-0 ${notification.is_read ? 'bg-primary-200' : 'bg-accent-500'}`} />
                        <span className="min-w-0 flex-1">
                          <span className={`block text-xs truncate ${notification.is_read ? 'text-primary-600' : 'font-semibold text-primary-900'}`}>
                            {notification.title}
                          </span>
                          <span className="block text-[11px] text-primary-500 mt-0.5 line-clamp-2">{notification.body}</span>
                          <span className="block text-[10px] text-primary-400 mt-1">
                            {at ? `${relativeDayLabel(at)} · ${fmtTime(at)} · ` : ''}
                            {timeAgo(notification.created_at)}
                          </span>
                        </span>
                      </button>
                    )
                  })
                )}
              </div>

              <button
                type="button"
                onClick={() => {
                  setOpen(false)
                  router.push('/schedule')
                }}
                className="w-full flex items-center justify-center gap-2 px-4 py-3 text-xs font-medium text-primary-700 hover:bg-primary-50 border-t border-primary-100 transition-colors"
              >
                <CalendarDays className="w-4 h-4" /> Open case schedule
              </button>
            </div>
          </>
        )}
      </div>

      <div className="fixed bottom-5 right-5 z-[300] w-[340px] max-w-[calc(100vw-2.5rem)] space-y-2 pointer-events-none">
        {toasts.map((toast) => {
          const at = parseUtc(toast.event_at)
          return (
            <div
              key={toast.id}
              className="pointer-events-auto bg-white rounded-xl shadow-2xl border border-primary-100 overflow-hidden animate-fade-in-up"
              style={{ animationDuration: '0.35s' }}
            >
              <div className="flex items-start gap-3 p-3">
                <span className="w-8 h-8 rounded-lg bg-accent-50 text-accent-700 flex items-center justify-center shrink-0">
                  <BellRing className="w-4 h-4" />
                </span>
                <div className="min-w-0 flex-1">
                  <p className="text-xs font-semibold text-primary-900 truncate">{toast.title}</p>
                  <p className="text-[11px] text-primary-500 mt-0.5 line-clamp-2">{toast.body}</p>
                  {at && (
                    <p className="text-[10px] text-primary-400 mt-1 flex items-center gap-1">
                      <Clock className="w-3 h-3" /> {relativeDayLabel(at)} · {fmtTime(at)}
                    </p>
                  )}
                  <div className="flex items-center gap-3 mt-2">
                    <button
                      type="button"
                      onClick={() => {
                        dismissToast(toast.id)
                        openScheduleItem(toast.event_id)
                      }}
                      className="text-[11px] font-semibold text-primary-700 hover:underline"
                    >
                      Open schedule
                    </button>
                    <button type="button" onClick={() => dismissToast(toast.id)} className="text-[11px] text-primary-400 hover:text-primary-700">
                      Dismiss
                    </button>
                  </div>
                </div>
                <button type="button" onClick={() => dismissToast(toast.id)} className="p-1 rounded text-primary-300 hover:text-primary-700" aria-label="Dismiss">
                  <X className="w-3.5 h-3.5" />
                </button>
              </div>
              <div className="h-0.5 bg-accent-400/70" />
            </div>
          )
        })}
      </div>
    </>
  )
}
