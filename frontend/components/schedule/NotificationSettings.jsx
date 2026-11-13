'use client'

import { useEffect, useState } from 'react'
import { BellRing, Loader2, Moon, Save, Volume2, X } from 'lucide-react'
import { api } from '@/lib/api'
import { DEFAULT_SETTINGS, REMINDER_OPTIONS } from '@/lib/schedule'

function Toggle({ checked, onChange, label, hint }) {
  return (
    <label className="flex items-start justify-between gap-4 py-2.5 cursor-pointer">
      <span>
        <span className="block text-sm font-medium text-primary-800">{label}</span>
        {hint && <span className="block text-[11px] text-primary-400 mt-0.5">{hint}</span>}
      </span>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        onClick={() => onChange(!checked)}
        className={`relative shrink-0 w-10 h-[22px] rounded-full transition-colors ${checked ? 'bg-primary-700' : 'bg-primary-200'}`}
      >
        <span
          className={`absolute top-[3px] w-4 h-4 rounded-full bg-white shadow transition-all ${checked ? 'left-[21px]' : 'left-[3px]'}`}
        />
      </button>
    </label>
  )
}

export default function NotificationSettings({ open, settings, onClose, onSaved }) {
  const [form, setForm] = useState({ ...DEFAULT_SETTINGS, ...(settings || {}) })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (open) {
      setForm({ ...DEFAULT_SETTINGS, ...(settings || {}) })
      setError('')
    }
  }, [open, settings])

  if (!open) return null

  const update = (field, value) => setForm((current) => ({ ...current, [field]: value }))

  const save = async () => {
    setSaving(true)
    setError('')
    try {
      const data = await api('/api/schedule/settings', {
        method: 'PUT',
        body: {
          desktop_notifications: form.desktop_notifications,
          in_app_toasts: form.in_app_toasts,
          sound: form.sound,
          default_reminder_minutes: Number(form.default_reminder_minutes),
          quiet_hours_enabled: form.quiet_hours_enabled,
          quiet_from: form.quiet_from,
          quiet_to: form.quiet_to,
          week_starts_monday: form.week_starts_monday,
        },
      })
      onSaved?.(data.settings)
    } catch (err) {
      setError(err.message || 'Could not save your notification settings.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-[130] bg-primary-950/60 backdrop-blur-sm overflow-y-auto">
      <div className="min-h-full flex items-start justify-center p-4">
        <div className="w-full max-w-lg my-10 bg-white rounded-2xl shadow-2xl border border-primary-100 overflow-hidden">
          <div className="flex items-start justify-between gap-4 px-5 py-4 border-b border-primary-100 bg-primary-50/50">
            <div className="flex items-center gap-3">
              <span className="w-9 h-9 rounded-xl bg-primary-800 text-accent-400 flex items-center justify-center">
                <BellRing className="w-4 h-4" />
              </span>
              <div>
                <h2 className="text-base font-serif font-bold text-primary-900">Notification settings</h2>
                <p className="text-[11px] text-primary-500">Choose how Ostade warns you before a hearing.</p>
              </div>
            </div>
            <button type="button" onClick={onClose} className="p-2 rounded-lg text-primary-400 hover:text-primary-800 hover:bg-white" aria-label="Close">
              <X className="w-4 h-4" />
            </button>
          </div>

          <div className="px-5 py-4 space-y-4">
            {error && <p className="text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">{error}</p>}

            <div className="divide-y divide-primary-50">
              <Toggle
                checked={form.desktop_notifications}
                onChange={(value) => update('desktop_notifications', value)}
                label="Desktop notifications"
                hint="A Windows notification when a reminder is due."
              />
              <Toggle
                checked={form.in_app_toasts}
                onChange={(value) => update('in_app_toasts', value)}
                label="In-app alerts"
                hint="A toast inside Ostade, plus the bell counter."
              />
              <Toggle
                checked={form.sound}
                onChange={(value) => update('sound', value)}
                label="Play a sound"
                hint="A short chime with each reminder."
              />
            </div>

            <div>
              <label className="block text-[11px] font-semibold uppercase tracking-wide text-primary-500 mb-1" htmlFor="default-reminder">
                Default reminder for new items
              </label>
              <select
                id="default-reminder"
                className="w-full px-3 py-2 border border-primary-200 rounded-lg text-sm text-primary-900 outline-none focus:ring-2 focus:ring-primary-600"
                value={form.default_reminder_minutes}
                onChange={(e) => update('default_reminder_minutes', Number(e.target.value))}
              >
                {REMINDER_OPTIONS.filter((option) => option.id >= 0).map((option) => (
                  <option key={option.id} value={option.id}>{option.label}</option>
                ))}
              </select>
            </div>

            <div className="rounded-xl border border-primary-100 bg-primary-50/40 p-3">
              <div className="flex items-center justify-between gap-3">
                <span className="flex items-center gap-2 text-sm font-medium text-primary-800">
                  <Moon className="w-4 h-4 text-primary-400" /> Quiet hours
                </span>
                <button
                  type="button"
                  role="switch"
                  aria-checked={form.quiet_hours_enabled}
                  onClick={() => update('quiet_hours_enabled', !form.quiet_hours_enabled)}
                  className={`relative w-10 h-[22px] rounded-full transition-colors ${form.quiet_hours_enabled ? 'bg-primary-700' : 'bg-primary-200'}`}
                >
                  <span className={`absolute top-[3px] w-4 h-4 rounded-full bg-white shadow transition-all ${form.quiet_hours_enabled ? 'left-[21px]' : 'left-[3px]'}`} />
                </button>
              </div>
              <p className="text-[11px] text-primary-400 mt-1">
                Reminders stay in the bell, but toasts, sound and desktop alerts are silenced.
              </p>
              {form.quiet_hours_enabled && (
                <div className="flex items-center gap-2 mt-3">
                  <input
                    type="time"
                    value={form.quiet_from}
                    onChange={(e) => update('quiet_from', e.target.value)}
                    className="px-2 py-1.5 border border-primary-200 rounded-lg text-xs text-primary-800 bg-white"
                  />
                  <span className="text-xs text-primary-400">to</span>
                  <input
                    type="time"
                    value={form.quiet_to}
                    onChange={(e) => update('quiet_to', e.target.value)}
                    className="px-2 py-1.5 border border-primary-200 rounded-lg text-xs text-primary-800 bg-white"
                  />
                </div>
              )}
            </div>

            <Toggle
              checked={form.week_starts_monday}
              onChange={(value) => update('week_starts_monday', value)}
              label="Week starts on Monday"
              hint="Changes the calendar layout only."
            />

            <div className="flex items-start gap-2 rounded-lg bg-primary-50 px-3 py-2 text-[11px] text-primary-500">
              <Volume2 className="w-3.5 h-3.5 text-primary-300 shrink-0 mt-0.5" />
              <span>Reminders are checked every 30 seconds while Ostade is open. Nothing is sent to a server.</span>
            </div>
          </div>

          <div className="flex items-center justify-end gap-2 px-5 py-4 border-t border-primary-100 bg-primary-50/40">
            <button type="button" onClick={onClose} className="btn-ghost text-sm py-2">Cancel</button>
            <button type="button" onClick={save} disabled={saving} className="btn-primary text-sm py-2 inline-flex items-center gap-2 disabled:opacity-60">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
              Save settings
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
