'use client'

import { useCallback, useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import {
  ArrowLeft,
  Briefcase,
  Check,
  ChevronRight,
  ClipboardList,
  Copy,
  Globe,
  Link2,
  Loader2,
  Mail,
  MessageCircle,
  Phone,
  Plus,
  Search,
  User,
  UserCheck,
  Users,
  X,
} from 'lucide-react'
import { api, getStoredUser, getToken } from '@/lib/api'
import { useI18n } from '@/lib/i18n'
import { localeFor } from '@/lib/locale'
import {
  INTAKE_STATUSES,
  categoryLabel,
  copyText,
  dateLabel,
  dateTimeLabel,
  money,
  publicBase,
  titleCase,
} from '@/lib/practice'
import StatusPill from '@/components/practice/StatusPill'
import { CopyButton, Empty, Field, INPUT, Notice, Section, Spinner, Tabs, TEXTAREA } from '@/components/practice/PracticeUI'

export default function ClientsPage() {
  const router = useRouter()
  const { lang } = useI18n()
  const locale = localeFor(lang)

  const [user, setUser] = useState(null)
  const [booting, setBooting] = useState(true)
  const [intakes, setIntakes] = useState([])
  const [matters, setMatters] = useState([])
  const [tab, setTab] = useState('intake')
  const [statusFilter, setStatusFilter] = useState('')
  const [query, setQuery] = useState('')
  const [selectedIntake, setSelectedIntake] = useState(null)
  const [note, setNote] = useState('')
  const [loading, setLoading] = useState(false)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    if (!getToken()) {
      router.replace('/login')
      return
    }
    const current = getStoredUser()
    if (current?.role === 'guest') {
      router.replace('/feed')
      return
    }
    setUser(current)
    const params = new URLSearchParams(window.location.search)
    const intakeParam = params.get('intake')
    if (intakeParam && /^\d+$/.test(intakeParam)) {
      setTab('intake')
      setSelectedIntake(Number(intakeParam))
    }
    if (params.get('tab') === 'clients') setTab('clients')
    setBooting(false)
  }, [router])

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [intakeData, matterData] = await Promise.all([
        api('/api/clients/intakes'),
        api('/api/matters?limit=500'),
      ])
      setIntakes(intakeData.intakes || [])
      setMatters(matterData.matters || [])
      setError('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (user) load()
  }, [user, load])

  const syncUrl = (params) => {
    const next = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== '' && value !== null && value !== undefined) next.set(key, value)
    })
    const suffix = next.toString()
    window.history.replaceState({}, '', `/clients${suffix ? `?${suffix}` : ''}`)
  }

  const openIntake = (intake) => {
    setSelectedIntake(intake.id)
    setNote(intake.lawyer_note || '')
    setTab('intake')
    syncUrl({ intake: intake.id })
  }

  const closeIntake = () => {
    setSelectedIntake(null)
    setNote('')
    syncUrl({ tab })
  }

  const currentIntake = useMemo(
    () => intakes.find((row) => row.id === selectedIntake) || null,
    [intakes, selectedIntake],
  )

  const filteredIntakes = useMemo(() => {
    const needle = query.trim().toLowerCase()
    return intakes.filter((row) => {
      if (statusFilter && row.status !== statusFilter) return false
      if (!needle) return true
      return [row.name, row.subject, row.email, row.company, row.phone]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(needle))
    })
  }, [intakes, query, statusFilter])

  const clients = useMemo(() => {
    const map = new Map()
    matters.forEach((matter) => {
      const name = matter.client_name || matter.client_company || matter.client_email
      if (!name) return
      const key = (matter.client_email || matter.client_name || matter.client_company || `matter-${matter.id}`).toLowerCase()
      if (!map.has(key)) {
        map.set(key, {
          key,
          name: matter.client_name || matter.client_company || matter.client_email,
          email: matter.client_email || '',
          phone: matter.client_phone || '',
          company: matter.client_company || '',
          matters: [],
          open: 0,
          unpaid: 0,
        })
      }
      const entry = map.get(key)
      entry.matters.push(matter)
      if (!entry.email && matter.client_email) entry.email = matter.client_email
      if (!entry.phone && matter.client_phone) entry.phone = matter.client_phone
      if (!entry.company && matter.client_company) entry.company = matter.client_company
      if (['active', 'hearing', 'pending', 'intake'].includes(matter.status)) entry.open += 1
      entry.unpaid += Number(matter.unpaid_total || 0)
    })
    const needle = query.trim().toLowerCase()
    return Array.from(map.values())
      .filter((client) => {
        if (!needle) return true
        return [client.name, client.email, client.phone, client.company]
          .filter(Boolean)
          .some((value) => String(value).toLowerCase().includes(needle))
      })
      .sort((a, b) => b.open - a.open || a.name.localeCompare(b.name))
  }, [matters, query])

  const enablePortal = async (matter) => {
    setBusy(`portal-${matter.id}`)
    try {
      const data = await api(`/api/matters/${matter.id}/portal?enabled=true`, { method: 'POST' })
      if (data.link) await copyText(data.link)
      setNotice(`Portal enabled for “${matter.title}”. The link was copied.`)
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const acceptIntake = async (intake) => {
    setBusy(`accept-${intake.id}`)
    try {
      const data = await api(`/api/clients/intakes/${intake.id}/accept`, { method: 'POST' })
      if (data.portal_link) await copyText(data.portal_link)
      setNotice(`Matter ${data.matter.reference} opened from ${intake.name}. Client portal link copied.`)
      await load()
      setSelectedIntake(null)
      syncUrl({ tab: 'intake' })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const declineIntake = async (intake) => {
    setBusy(`decline-${intake.id}`)
    try {
      await api(`/api/clients/intakes/${intake.id}/decline`, {
        method: 'POST',
        body: { lawyer_note: note },
      })
      setNotice('Request declined.')
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const saveNote = async (intake) => {
    setBusy(`note-${intake.id}`)
    try {
      await api(`/api/clients/intakes/${intake.id}/note`, {
        method: 'POST',
        body: { lawyer_note: note },
      })
      setNotice('Note saved.')
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  if (booting || !user) return <Spinner label="Opening client intake…" />

  const intakeLink = `${publicBase()}/intake/?l=${user.username}`
  const newCount = intakes.filter((row) => row.status === 'new').length
  const reviewingCount = intakes.filter((row) => row.status === 'reviewing').length
  const convertedCount = intakes.filter((row) => ['accepted', 'converted'].includes(row.status)).length

  return (
    <div className="min-h-screen bg-gradient-hero py-8">
      <div className="container mx-auto max-w-6xl px-4">
        <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="font-serif text-2xl font-bold text-primary-900">Clients &amp; intake</h1>
            <p className="mt-0.5 text-sm text-primary-500">
              Turn public requests into matters, and give every client a private window into their file.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <CopyButton value={intakeLink} label="Copy intake link" />
            <a
              href={`/intake/?l=${user.username}`}
              target="_blank"
              rel="noreferrer"
              className="btn-secondary inline-flex items-center gap-1.5 py-2 text-sm"
            >
              <Globe className="h-4 w-4" /> Preview form
            </a>
            <Link href="/matters?new=1" className="btn-primary inline-flex items-center gap-1.5 py-2 text-sm">
              <Plus className="h-4 w-4" /> New matter
            </Link>
          </div>
        </div>

        <Notice tone="error" onClose={() => setError('')}>{error}</Notice>
        <Notice tone="success" onClose={() => setNotice('')}>{notice}</Notice>

        <div className="mb-4 rounded-2xl border border-primary-100 bg-white p-4">
          <div className="flex flex-wrap items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary-800 text-accent-400">
              <Link2 className="h-5 w-5" />
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-xs font-semibold text-primary-900">Your public intake link</p>
              <p className="truncate text-[11px] text-primary-400">{intakeLink}</p>
            </div>
            <span className="rounded-full bg-primary-50 px-2 py-1 text-[10px] font-semibold text-primary-500">
              @{user.username}
            </span>
          </div>
          <p className="mt-2 text-[11px] text-primary-400">
            Share it on your profile, your website or a business card. Requests arrive here and can be converted into a matter in one click.
          </p>
        </div>

        <div className="mb-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { label: 'New requests', value: newCount, icon: ClipboardList, tone: 'amber' },
            { label: 'In review', value: reviewingCount, icon: Search, tone: 'sky' },
            { label: 'Converted', value: convertedCount, icon: UserCheck, tone: 'emerald' },
            { label: 'Clients', value: clients.length, icon: Users, tone: 'primary' },
          ].map((stat) => (
            <div key={stat.label} className="rounded-2xl border border-primary-100 bg-white p-4">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-[10px] uppercase tracking-wide text-primary-400">{stat.label}</p>
                  <p className="mt-1 text-2xl font-bold text-primary-900">{stat.value}</p>
                </div>
                <span className={`flex h-9 w-9 items-center justify-center rounded-xl ${
                  stat.tone === 'amber' ? 'bg-amber-50 text-amber-600'
                    : stat.tone === 'sky' ? 'bg-sky-50 text-sky-600'
                      : stat.tone === 'emerald' ? 'bg-emerald-50 text-emerald-600'
                        : 'bg-primary-50 text-primary-700'
                }`}>
                  <stat.icon className="h-4 w-4" />
                </span>
              </div>
            </div>
          ))}
        </div>

        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <Tabs
            value={tab}
            onChange={(next) => {
              setTab(next)
              setSelectedIntake(null)
              syncUrl({ tab: next })
            }}
            items={[
              { id: 'intake', label: 'Requests', icon: ClipboardList, count: intakes.length },
              { id: 'clients', label: 'Clients', icon: Users, count: clients.length },
            ]}
          />
          <div className="flex flex-1 items-center justify-end gap-1.5">
            <div className="relative w-full max-w-[240px]">
              <Search className="pointer-events-none absolute start-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-primary-300" />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={tab === 'intake' ? 'Search requests…' : 'Search clients…'}
                className={`${INPUT} py-1.5 ps-8 text-xs`}
              />
            </div>
            {tab === 'intake' ? (
              <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className={`${INPUT} w-auto py-1.5 text-xs`}>
                <option value="">All statuses</option>
                {INTAKE_STATUSES.map((status) => <option key={status.id} value={status.id}>{status.label}</option>)}
              </select>
            ) : null}
          </div>
        </div>

        {loading ? (
          <Section><Spinner label="Loading clients…" /></Section>
        ) : tab === 'intake' ? (
          <div className={`grid gap-4 ${currentIntake ? 'lg:grid-cols-[320px_1fr]' : ''}`}>
            <div className="space-y-1.5">
              {filteredIntakes.length === 0 ? (
                <Section>
                  <Empty
                    icon={ClipboardList}
                    title="No requests match"
                    text={intakes.length === 0 ? 'Share your intake link to start receiving client requests.' : 'Try a different status or search.'}
                  />
                </Section>
              ) : (
                filteredIntakes.map((intake) => (
                  <button
                    key={intake.id}
                    type="button"
                    onClick={() => openIntake(intake)}
                    className={`w-full rounded-2xl border bg-white p-3.5 text-left transition-colors ${
                      selectedIntake === intake.id ? 'border-primary-300 ring-1 ring-primary-200' : 'border-primary-100 hover:border-primary-200'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <p className="line-clamp-1 text-xs font-semibold text-primary-900">{intake.name}</p>
                      <StatusPill status={intake.status} />
                    </div>
                    <p className="mt-1 line-clamp-2 text-[11px] text-primary-600">{intake.subject}</p>
                    <p className="mt-1 truncate text-[10px] text-primary-400">
                      {categoryLabel(intake.category)} · {intake.urgency} priority · {dateLabel(intake.created_at, locale)}
                    </p>
                    <div className="mt-1.5 flex items-center gap-2 text-[10px] text-primary-400">
                      {intake.email ? <span className="inline-flex items-center gap-0.5"><Mail className="h-3 w-3" /> email</span> : null}
                      {intake.phone ? <span className="inline-flex items-center gap-0.5"><Phone className="h-3 w-3" /> phone</span> : null}
                      {intake.company ? <span className="truncate">{intake.company}</span> : null}
                    </div>
                  </button>
                ))
              )}
            </div>

            {currentIntake ? (
              <div className="space-y-4">
                <div className="rounded-2xl border border-primary-100 bg-white p-5">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <StatusPill status={currentIntake.status} />
                        <span className="text-[10px] font-semibold uppercase tracking-wide text-primary-400">{categoryLabel(currentIntake.category)}</span>
                        <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold uppercase text-amber-700">{currentIntake.urgency}</span>
                      </div>
                      <h2 className="mt-2 font-serif text-xl font-bold text-primary-900">{currentIntake.subject}</h2>
                      <p className="mt-1 text-xs text-primary-500">
                        From {currentIntake.name}
                        {currentIntake.company ? ` · ${currentIntake.company}` : ''}
                        {' · '}{dateTimeLabel(currentIntake.created_at, locale)}
                      </p>
                    </div>
                    <button type="button" onClick={closeIntake} className="rounded-lg p-1.5 text-primary-400 hover:bg-primary-50 hover:text-primary-700">
                      <X className="h-4 w-4" />
                    </button>
                  </div>

                  <div className="mt-4 grid gap-2 sm:grid-cols-3">
                    {[
                      { icon: Mail, label: 'Email', value: currentIntake.email || '—' },
                      { icon: Phone, label: 'Phone', value: currentIntake.phone || '—' },
                      { icon: MessageCircle, label: 'Prefers', value: titleCase(currentIntake.preferred_contact) },
                    ].map((item) => (
                      <div key={item.label} className="rounded-xl bg-primary-50/60 px-3 py-2">
                        <p className="flex items-center gap-1 text-[10px] uppercase tracking-wide text-primary-400"><item.icon className="h-3 w-3" /> {item.label}</p>
                        <p className="mt-0.5 truncate text-xs font-medium text-primary-800">{item.value}</p>
                      </div>
                    ))}
                  </div>

                  {currentIntake.description ? (
                    <div className="mt-3 rounded-xl border border-primary-100 p-3">
                      <p className="text-[10px] uppercase tracking-wide text-primary-400">What they need</p>
                      <p className="mt-1 whitespace-pre-line text-xs leading-relaxed text-primary-700">{currentIntake.description}</p>
                    </div>
                  ) : null}

                  <div className="mt-4 flex flex-wrap gap-2">
                    {currentIntake.status !== 'converted' && currentIntake.status !== 'accepted' ? (
                      <button
                        type="button"
                        onClick={() => acceptIntake(currentIntake)}
                        disabled={busy === `accept-${currentIntake.id}`}
                        className="btn-primary inline-flex items-center gap-1.5 py-2 text-xs disabled:opacity-50"
                      >
                        {busy === `accept-${currentIntake.id}` ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Check className="h-3.5 w-3.5" />}
                        Accept &amp; open matter
                      </button>
                    ) : (
                      <Link href={`/matters?m=${currentIntake.matter_id}`} className="btn-primary inline-flex items-center gap-1.5 py-2 text-xs">
                        <Briefcase className="h-3.5 w-3.5" /> Open the matter
                      </Link>
                    )}
                    <a href={`mailto:${currentIntake.email}`} className="btn-secondary inline-flex items-center gap-1.5 py-2 text-xs">
                      <Mail className="h-3.5 w-3.5" /> Reply by email
                    </a>
                    {currentIntake.phone ? (
                      <a href={`tel:${currentIntake.phone}`} className="btn-secondary inline-flex items-center gap-1.5 py-2 text-xs">
                        <Phone className="h-3.5 w-3.5" /> Call
                      </a>
                    ) : null}
                    {!['declined', 'converted', 'accepted'].includes(currentIntake.status) ? (
                      <button
                        type="button"
                        onClick={() => declineIntake(currentIntake)}
                        disabled={busy === `decline-${currentIntake.id}`}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-white px-3 py-2 text-xs font-medium text-red-600 hover:bg-red-50 disabled:opacity-50"
                      >
                        Decline
                      </button>
                    ) : null}
                  </div>
                </div>

                <Section title="Internal note" subtitle="Only your practice can see this. It is not sent to the client.">
                  <textarea value={note} onChange={(e) => setNote(e.target.value)} className={TEXTAREA} placeholder="Conflicts check, fee discussion, next step…" />
                  <div className="mt-2 flex justify-end">
                    <button
                      type="button"
                      onClick={() => saveNote(currentIntake)}
                      disabled={busy === `note-${currentIntake.id}`}
                      className="btn-secondary inline-flex items-center gap-1.5 py-2 text-xs disabled:opacity-50"
                    >
                      {busy === `note-${currentIntake.id}` ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Check className="h-3.5 w-3.5" />}
                      Save note
                    </button>
                  </div>
                </Section>
              </div>
            ) : null}
          </div>
        ) : (
          <div className="space-y-3">
            {clients.length === 0 ? (
              <Section>
                <Empty
                  icon={Users}
                  title="No clients yet"
                  text="A client appears here as soon as you open a matter with a client name."
                  action={<Link href="/matters?new=1" className="btn-primary inline-flex items-center gap-1.5 py-2 text-xs"><Plus className="h-3.5 w-3.5" /> Open a matter</Link>}
                />
              </Section>
            ) : (
              clients.map((client) => (
                <div key={client.key} className="rounded-2xl border border-primary-100 bg-white p-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="flex items-start gap-3">
                      <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary-800 text-sm font-bold text-accent-400">
                        {client.name.slice(0, 2).toUpperCase()}
                      </span>
                      <div>
                        <p className="text-sm font-semibold text-primary-900" data-no-translate>{client.name}</p>
                        <p className="text-[11px] text-primary-500">
                          {client.company && client.company !== client.name ? `${client.company} · ` : ''}
                          {client.email || 'no email'}
                          {client.phone ? ` · ${client.phone}` : ''}
                        </p>
                        <p className="mt-0.5 text-[10px] text-primary-400">
                          {client.matters.length} matter{client.matters.length === 1 ? '' : 's'} · {client.open} open
                          {client.unpaid > 0 ? ` · ${money(client.unpaid)} outstanding` : ''}
                        </p>
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      {client.email ? (
                        <a href={`mailto:${client.email}`} className="rounded-lg border border-primary-200 bg-white px-2.5 py-1.5 text-[11px] font-medium text-primary-700 hover:bg-primary-50">
                          Email
                        </a>
                      ) : null}
                      <Link href={`/invoices?new=1&client=${encodeURIComponent(client.name)}`} className="rounded-lg border border-primary-200 bg-white px-2.5 py-1.5 text-[11px] font-medium text-primary-700 hover:bg-primary-50">
                        Invoice
                      </Link>
                      <Link href={`/matters?q=${encodeURIComponent(client.name)}`} className="rounded-lg border border-primary-200 bg-white px-2.5 py-1.5 text-[11px] font-medium text-primary-700 hover:bg-primary-50">
                        Matters
                      </Link>
                    </div>
                  </div>

                  <div className="mt-3 divide-y divide-primary-50 rounded-xl border border-primary-100">
                    {client.matters.map((matter) => (
                      <div key={matter.id} className="flex flex-wrap items-center gap-2 px-3 py-2">
                        <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-primary-50 text-primary-600"><Briefcase className="h-3.5 w-3.5" /></span>
                        <div className="min-w-0 flex-1">
                          <Link href={`/matters?m=${matter.id}`} className="block truncate text-xs font-semibold text-primary-900 hover:underline">
                            {matter.title}
                          </Link>
                          <p className="truncate text-[10px] text-primary-400">
                            {matter.reference} · {categoryLabel(matter.category)} · {matter.court || 'no court'}
                          </p>
                        </div>
                        <StatusPill status={matter.status} />
                        {matter.portal_enabled && matter.portal_token ? (
                          <CopyButton value={`${publicBase()}/portal/?t=${matter.portal_token}`} label="Portal" />
                        ) : (
                          <button
                            type="button"
                            onClick={() => enablePortal(matter)}
                            disabled={busy === `portal-${matter.id}`}
                            className="inline-flex items-center gap-1 rounded-lg border border-primary-200 bg-white px-2 py-1.5 text-[11px] font-medium text-primary-600 hover:bg-primary-50 disabled:opacity-50"
                          >
                            {busy === `portal-${matter.id}` ? <Loader2 className="h-3 w-3 animate-spin" /> : <Globe className="h-3 w-3" />}
                            Enable portal
                          </button>
                        )}
                        <Link href={`/matters?m=${matter.id}`} className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-primary-500 hover:text-primary-800">
                          Open <ChevronRight className="h-3 w-3" />
                        </Link>
                      </div>
                    ))}
                  </div>
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </div>
  )
}
