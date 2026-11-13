'use client'

import { Plus, Flag } from 'lucide-react'
import {
  CATEGORY_MAP,
  dayKey,
  eventsOnDay,
  fmtTime,
  getWeekdays,
  monthMatrix,
  parseUtc,
  sameDay,
  sameMonth,
  withAlpha,
} from '@/lib/schedule'

function EventPill({ event, onOpen }) {
  const color = CATEGORY_MAP[event.category]?.color || '#475569'
  const done = event.status === 'completed'
  const cancelled = event.status === 'cancelled'
  return (
    <button
      type="button"
      title={`${event.title} · ${event.category_label}`}
      onClick={(e) => {
        e.stopPropagation()
        onOpen(event)
      }}
      className={`w-full text-left rounded-md px-1.5 py-[3px] text-[10px] leading-tight truncate border-l-[3px] transition-opacity hover:opacity-80 ${
        cancelled ? 'line-through opacity-50' : done ? 'opacity-60' : ''
      }`}
      style={{ borderLeftColor: color, backgroundColor: withAlpha(color, '16') }}
    >
      <span className="font-semibold tabular-nums text-primary-800">{fmtTime(parseUtc(event.starts_at))}</span>{' '}
      <span data-no-translate className="text-primary-700">{event.title}</span>
      {(event.priority === 'high' || event.priority === 'critical') && !cancelled && (
        <Flag className="inline w-2.5 h-2.5 ml-0.5 align-baseline" style={{ color: event.priority === 'critical' ? '#dc2626' : '#d97706' }} />
      )}
    </button>
  )
}

export default function MonthGrid({
  cursor,
  events,
  selectedDay,
  mondayFirst = true,
  onSelectDay,
  onOpenEvent,
  onCreate,
}) {
  const cells = monthMatrix(cursor.getFullYear(), cursor.getMonth(), mondayFirst)
  const weekdays = getWeekdays(mondayFirst)
  const today = new Date()

  return (
    <div className="bg-white rounded-2xl border border-primary-100 overflow-hidden">
      <div className="grid grid-cols-7 bg-primary-50/70 border-b border-primary-100">
        {weekdays.map((label) => (
          <div key={label} className="py-2 text-center text-[10px] uppercase tracking-[0.12em] text-primary-400 font-semibold">
            {label}
          </div>
        ))}
      </div>

      <div className="grid grid-cols-7">
        {cells.map((day) => {
          const dayEvents = eventsOnDay(events, day)
          const inMonth = sameMonth(day, cursor)
          const isToday = sameDay(day, today)
          const isSelected = sameDay(day, selectedDay)
          return (
            <div
              key={dayKey(day)}
              onClick={() => onSelectDay(day)}
              onDoubleClick={() => onCreate(day)}
              className={`group relative min-h-[110px] border-b border-r border-primary-50 p-1.5 cursor-pointer transition-colors ${
                inMonth ? 'bg-white hover:bg-primary-50/40' : 'bg-primary-50/20'
              } ${isSelected ? 'ring-2 ring-inset ring-accent-400/70' : ''}`}
            >
              <div className="flex items-center justify-between mb-1">
                <span
                  className={`text-[11px] font-semibold w-6 h-6 flex items-center justify-center rounded-full ${
                    isToday ? 'bg-primary-800 text-white shadow-sm' : inMonth ? 'text-primary-700' : 'text-primary-300'
                  }`}
                >
                  {day.getDate()}
                </span>
                <button
                  type="button"
                  title="Add a hearing on this day"
                  onClick={(e) => {
                    e.stopPropagation()
                    onCreate(day)
                  }}
                  className="opacity-0 group-hover:opacity-100 focus:opacity-100 p-0.5 rounded text-primary-400 hover:text-primary-800 hover:bg-primary-100 transition-all"
                >
                  <Plus className="w-3.5 h-3.5" />
                </button>
              </div>

              <div className="space-y-[3px]">
                {dayEvents.slice(0, 3).map((event) => (
                  <EventPill key={event.id} event={event} onOpen={onOpenEvent} />
                ))}
                {dayEvents.length > 3 && (
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation()
                      onSelectDay(day)
                    }}
                    className="text-[10px] text-primary-400 hover:text-primary-700 pl-1"
                  >
                    +{dayEvents.length - 3} more
                  </button>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
