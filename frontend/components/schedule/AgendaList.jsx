'use client'

import {
  AlertTriangle,
  BellRing,
  CheckCircle2,
  Clock,
  Gavel,
  MapPin,
  Plus,
  User,
} from 'lucide-react'
import {
  CATEGORY_MAP,
  STATUS_MAP,
  groupEventsByDay,
  humanDuration,
  parseUtc,
  relativeDayLabel,
  fmtTimeRange,
  withAlpha,
} from '@/lib/schedule'

function AgendaCard({ event, onOpen }) {
  const color = CATEGORY_MAP[event.category]?.color || '#475569'
  const start = parseUtc(event.starts_at)
  const status = STATUS_MAP[event.status] || STATUS_MAP.scheduled
  const cancelled = event.status === 'cancelled'
  const done = event.status === 'completed'
  const hasConflict = (event.conflicts || []).length > 0 && event.status === 'scheduled'

  return (
    <button
      type="button"
      onClick={() => onOpen(event)}
      className={`group w-full text-left bg-white rounded-xl border border-primary-100 hover:border-primary-300 hover:shadow-md transition-all p-3 flex gap-3 ${
        cancelled ? 'opacity-60' : ''
      }`}
      style={{ borderLeftWidth: 4, borderLeftColor: color }}
    >
      <div className="w-20 shrink-0 text-right pt-0.5">
        <p className="text-sm font-semibold text-primary-900 tabular-nums">{fmtTimeRange(start, event.duration_minutes).split(' – ')[0]}</p>
        <p className="text-[10px] text-primary-400 tabular-nums">{fmtTimeRange(start, event.duration_minutes).split(' – ')[1]}</p>
        <p className="text-[10px] text-primary-300 mt-0.5">{humanDuration(event.duration_minutes)}</p>
      </div>

      <div className="min-w-0 flex-1">
        <div className="flex items-start gap-2">
          <div className="min-w-0 flex-1">
            <p data-no-translate className={`text-sm font-semibold text-primary-900 truncate ${cancelled ? 'line-through' : ''}`}>{event.title}</p>
            <div className="flex flex-wrap items-center gap-1.5 mt-1">
              <span
                className="text-[10px] font-medium px-1.5 py-0.5 rounded-full"
                style={{ backgroundColor: withAlpha(color, '18'), color }}
              >
                {event.category_label}
              </span>
              <span className="text-[10px] text-primary-500 bg-primary-50 px-1.5 py-0.5 rounded-full">{event.event_type_label}</span>
              {event.case_number && (
                <span data-no-translate className="text-[10px] text-primary-400 font-mono">{event.case_number}</span>
              )}
              {event.priority === 'critical' && (
                <span className="text-[10px] font-semibold text-red-700 bg-red-50 px-1.5 py-0.5 rounded-full">Critical</span>
              )}
              {event.priority === 'high' && (
                <span className="text-[10px] font-semibold text-amber-700 bg-amber-50 px-1.5 py-0.5 rounded-full">High</span>
              )}
            </div>
          </div>

          <div className="flex flex-col items-end gap-1 shrink-0">
            <span
              className="text-[10px] font-medium px-1.5 py-0.5 rounded-full whitespace-nowrap"
              style={{ backgroundColor: withAlpha(status.color, '16'), color: status.color }}
            >
              {status.label}
            </span>
            {hasConflict && (
              <span className="inline-flex items-center gap-1 text-[10px] font-medium text-amber-700">
                <AlertTriangle className="w-3 h-3" /> Overlap
              </span>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 mt-2 text-[11px] text-primary-500">
          {event.court && (
            <span className="inline-flex items-center gap-1 min-w-0">
              <Gavel className="w-3 h-3 text-primary-300 shrink-0" />
              <span className="truncate">
                <span data-no-translate>{event.court}</span>
                {event.room ? (
                  <>
                    {' · '}
                    <span>room</span>{' '}
                    <span data-no-translate>{event.room}</span>
                  </>
                ) : null}
              </span>
            </span>
          )}
          {event.client_name && (
            <span className="inline-flex items-center gap-1">
              <User className="w-3 h-3 text-primary-300" /> <span data-no-translate>{event.client_name}</span>
            </span>
          )}
          {event.location && (
            <span className="inline-flex items-center gap-1 min-w-0">
              <MapPin className="w-3 h-3 text-primary-300 shrink-0" />
              <span data-no-translate className="truncate">{event.location}</span>
            </span>
          )}
          {event.reminder_minutes >= 0 && (
            <span className="inline-flex items-center gap-1 text-primary-400">
              <BellRing className="w-3 h-3" /> {event.reminder_minutes === 0 ? 'at start' : `${humanDuration(event.reminder_minutes)} before`}
            </span>
          )}
          {done && (
            <span className="inline-flex items-center gap-1 text-emerald-600">
              <CheckCircle2 className="w-3 h-3" /> Completed
            </span>
          )}
        </div>
      </div>
    </button>
  )
}

export default function AgendaList({ events, onOpenEvent, onCreate }) {
  const groups = groupEventsByDay(events)

  if (groups.length === 0) {
    return (
      <div className="bg-white rounded-2xl border border-primary-100 p-10 text-center">
        <div className="w-14 h-14 rounded-2xl bg-primary-50 flex items-center justify-center mx-auto mb-3">
          <Clock className="w-6 h-6 text-primary-300" />
        </div>
        <p className="text-sm font-semibold text-primary-800">Nothing on the docket yet</p>
        <p className="text-xs text-primary-400 mt-1 max-w-sm mx-auto">
          Add a hearing, a filing deadline or a client meeting. You can also double-click any day in the month view.
        </p>
        <button type="button" onClick={() => onCreate(new Date())} className="btn-primary text-sm py-2 mt-4 inline-flex items-center gap-2">
          <Plus className="w-4 h-4" /> Add to schedule
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-5">
      {groups.map((group) => (
        <div key={group.key}>
          <div className="flex items-center gap-2 mb-2">
            <h3 className="text-sm font-semibold text-primary-900">{relativeDayLabel(group.date)}</h3>
            <span className="text-[11px] text-primary-400">
              {group.date.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })}
            </span>
            <span className="h-px flex-1 bg-primary-100" />
            <span className="text-[10px] uppercase tracking-wide text-primary-400">
              {group.events.length} {group.events.length === 1 ? 'item' : 'items'}
            </span>
          </div>
          <div className="space-y-2">
            {group.events.map((event) => (
              <AgendaCard key={event.id} event={event} onOpen={onOpenEvent} />
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}
