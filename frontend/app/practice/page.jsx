'use client'

import { useCallback, useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import {
  AlertTriangle,
  ArrowRight,
  BadgeCheck,
  Briefcase,
  Building2,
  CalendarClock,
  ClipboardList,
  FileSignature,
  Loader2,
  Plus,
  ReceiptText,
  Search,
  Star,
  Users,
} from 'lucide-react'
import { api, getStoredUser, getToken } from '@/lib/api'
import { useI18n } from '@/lib/i18n'
import { localeFor } from '@/lib/locale'
import {
  MATTER_STATUSES,
  categoryLabel,
  dateTimeLabel,
  money,
  titleCase,
} from '@/lib/practice'
import StatusPill from '@/components/practice/StatusPill'

const MODULES = [
  { href: '/matters', icon: Briefcase, title: 'Matters', text: 'Every file, document, hearing and deadline in one place.' },
  { href: '/clients', icon: Users, title: 'Clients & intake', text: 'Turn requests into matters and share a private portal.' },
  { href: '/invoices', icon: ReceiptText, title: 'Invoices', text: 'Bill a client, send it and record or collect payment.' },
  { href: '/signatures', icon: FileSignature, title: 'Signatures', text: 'Send engagement letters and settlements for signature.' },
  { href: '/firm', icon: Building2, title: 'Firm & team', text: 'Invite colleagues, set roles and share the practice.' },
  { href: '/search', icon: Search, title: 'Search', text: 'One query across matters, documents, people and invoices.' },
]

function StatCard({ label, value, hint, icon: Icon, tone = 'primary' }) {
  const tones = {
    primary: 'bg-primary-800 text-accent-400',
    emerald: 'bg-emerald-600 text-white',
    amber: 'bg-amber-500 text-white',
    indigo: 'bg-indigo-600 text-white',
  }
  return (
    <div className="rounded-2xl border border-primary-100 bg-white p-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[10px] uppercase tracking-wide text-primary-400">{label}</p>
          <p className="mt-1 text-2xl font-bold text-primary-900">{value}</p>
          {hint ? <p className="mt-0.5 text-[11px] text-primary-400">{hint}</p> : null}
        </div>
        <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${tones[tone] || tones.primary}`}>
          <Icon className="h-5 w-5" />
        </span>
      </div>
    </div>
  )
}

export default function PracticePage() {
  const router = useRouter()
  const { lang } = useI18n()
  const locale = localeFor(lang)

  const [user, setUser] = useState(null)
  const [summary, setSummary] = useState(null)
  const [intakes, setIntakes] = useState([])
  const [firm, setFirm] = useState(null)
  const [invoiceSummary, setInvoiceSummary] = useState(null)
  const [pendingSignatures, setPendingSignatures] = useState(0)
  const [verification, setVerification] = useState(null)
  const [reviews, setReviews] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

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
  }, [router])

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    const results = await Promise.allSettled([
      api('/api/matters/summary'),
      api('/api/clients/intakes?status=new'),
      api('/api/firms/mine'),
      api('/api/invoices/summary'),
      api('/api/signatures?status=pending'),
      api('/api/verification/me'),
      api('/api/reviews/me'),
    ])
    const [summaryRes, intakesRes, firmRes, invoiceRes, signatureRes, verificationRes, reviewsRes] = results
    if (summaryRes.status === 'fulfilled') setSummary(summaryRes.value)
    if (intakesRes.status === 'fulfilled') setIntakes(intakesRes.value.intakes || [])
    if (firmRes.status === 'fulfilled') setFirm(firmRes.value.firm)
    if (invoiceRes.status === 'fulfilled') setInvoiceSummary(invoiceRes.value)
    if (signatureRes.status === 'fulfilled') setPendingSignatures(signatureRes.value.count || 0)
    if (verificationRes.status === 'fulfilled') setVerification(verificationRes.value)
    if (reviewsRes.status === 'fulfilled') setReviews(reviewsRes.value)
    if (summaryRes.status === 'rejected') setError(summaryRes.reason?.message || 'Could not load the practice dashboard.')
    setLoading(false)
  }, [])

  useEffect(() => {
    if (user) load()
  }, [user, load])

  if (!user || loading) {
    return (
      <div className="flex min-h-screen items-center justify-center text-primary-400">
        <Loader2 className="me-2 h-5 w-5 animate-spin" /> Loading practice…
      </div>
    )
  }

  const upcoming = summary?.upcoming || []
  const byStatus = summary?.by_status || {}
  const verificationState = verification?.is_verified
    ? 'approved'
    : verification?.latest?.status === 'pending'
      ? 'pending'
      : verification?.latest?.status === 'rejected'
        ? 'rejected'
        : 'missing'

  return (
    <div className="min-h-screen bg-gradient-hero py-8">
      <div className="container mx-auto max-w-6xl px-4">
        <div className="mb-5 flex flex-wrap items-start justify-between gap-4 rounded-2xl border border-primary-100 bg-white p-6">
          <div className="flex items-start gap-4">
            <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-primary-800 text-accent-400 shadow-lg shadow-primary-800/25">
              <Briefcase className="h-6 w-6" />
            </span>
            <div>
              <h1 className="font-serif text-2xl font-bold text-primary-900">Practice</h1>
              <p className="mt-1 max-w-xl text-sm text-primary-500">
                The operating system for your firm: matters, clients, deadlines, invoices and signatures.
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link href="/matters?new=1" className="btn-primary inline-flex items-center gap-2 py-2 text-sm">
              <Plus className="h-4 w-4" /> New matter
            </Link>
            <Link href="/invoices?new=1" className="btn-secondary inline-flex items-center gap-2 py-2 text-sm">
              <ReceiptText className="h-4 w-4" /> New invoice
            </Link>
          </div>
        </div>

        {error && (
          <div className="mb-4 flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <span className="flex-1">{error}</span>
            <button type="button" onClick={() => setError('')} className="text-red-400 hover:text-red-700">Dismiss</button>
          </div>
        )}

        <div className="mb-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard label="Open matters" value={summary?.active ?? 0} hint={`${summary?.total ?? 0} in total`} icon={Briefcase} />
          <StatCard
            label="Outstanding"
            value={money(summary?.unpaid_total ?? invoiceSummary?.outstanding ?? 0, summary?.currency)}
            hint="Invoices sent or overdue"
            icon={ReceiptText}
            tone="amber"
          />
          <StatCard label="New requests" value={intakes.length} hint="Waiting for a decision" icon={ClipboardList} tone="indigo" />
          <StatCard label="Signatures" value={pendingSignatures} hint="Waiting to be signed" icon={FileSignature} tone="emerald" />
        </div>

        <div className="grid gap-5 lg:grid-cols-3">
          <div className="lg:col-span-2 space-y-5">
            <div className="rounded-2xl border border-primary-100 bg-white p-5">
              <div className="mb-3 flex items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-primary-900">Next on the docket</h2>
                <Link href="/schedule" className="inline-flex items-center gap-1 text-[11px] font-medium text-primary-500 hover:text-primary-800">
                  Full schedule <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
              {upcoming.length === 0 ? (
                <p className="text-xs text-primary-400">No hearing or deadline scheduled. Add one from a matter.</p>
              ) : (
                <div className="space-y-2">
                  {upcoming.map((event) => (
                    <Link
                      key={event.id}
                      href={`/matters?m=${event.matter_id}`}
                      className="flex items-center gap-3 rounded-xl border border-primary-100 px-3 py-2.5 transition-colors hover:border-primary-200 hover:bg-primary-50/40"
                    >
                      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary-50 text-primary-600">
                        <CalendarClock className="h-4 w-4" />
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-xs font-semibold text-primary-900">{event.title}</p>
                        <p className="truncate text-[11px] text-primary-400">
                          {event.matter_title ? `${event.matter_title} · ` : ''}
                          {dateTimeLabel(event.starts_at, locale)}
                        </p>
                      </div>
                      <StatusPill status={event.category} label={event.category_label} />
                    </Link>
                  ))}
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-primary-100 bg-white p-5">
              <div className="mb-3 flex items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-primary-900">Pipeline</h2>
                <Link href="/matters" className="inline-flex items-center gap-1 text-[11px] font-medium text-primary-500 hover:text-primary-800">
                  Open matters <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
              <div className="flex flex-wrap gap-2">
                {MATTER_STATUSES.map((status) => (
                  <Link
                    key={status.id}
                    href={`/matters?status=${status.id}`}
                    className="inline-flex items-center gap-2 rounded-xl border border-primary-100 px-3 py-2 text-xs text-primary-700 transition-colors hover:bg-primary-50"
                  >
                    <span className="font-semibold text-primary-900">{byStatus[status.id] || 0}</span>
                    {status.label}
                  </Link>
                ))}
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              {MODULES.map((module) => (
                <Link
                  key={module.href}
                  href={module.href}
                  className="group rounded-2xl border border-primary-100 bg-white p-4 transition-all hover:-translate-y-0.5 hover:border-primary-200 hover:shadow-md"
                >
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary-50 text-primary-700 group-hover:bg-primary-800 group-hover:text-accent-400">
                    <module.icon className="h-4 w-4" />
                  </span>
                  <p className="mt-2 text-sm font-semibold text-primary-900">{module.title}</p>
                  <p className="mt-0.5 text-[11px] leading-relaxed text-primary-500">{module.text}</p>
                </Link>
              ))}
            </div>
          </div>

          <div className="space-y-5">
            <div className="rounded-2xl border border-primary-100 bg-white p-5">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-primary-900">Firm</h2>
                <Link href="/firm" className="text-[11px] font-medium text-primary-500 hover:text-primary-800">
                  Manage
                </Link>
              </div>
              {firm ? (
                <>
                  <p className="mt-2 font-serif text-lg font-bold text-primary-900" data-no-translate>{firm.name}</p>
                  <p className="text-[11px] text-primary-400">
                    {firm.city ? `${firm.city} · ` : ''}
                    {firm.member_count} member{firm.member_count === 1 ? '' : 's'} · you are {firm.my_role}
                  </p>
                  <div className="mt-3 grid grid-cols-2 gap-2 text-center">
                    <div className="rounded-xl bg-primary-50/60 px-2 py-2">
                      <p className="text-base font-bold text-primary-900">{firm.member_count}</p>
                      <p className="text-[10px] uppercase tracking-wide text-primary-400">Members</p>
                    </div>
                    <div className="rounded-xl bg-primary-50/60 px-2 py-2">
                      <p className="text-base font-bold text-primary-900">{firm.invite_code}</p>
                      <p className="text-[10px] uppercase tracking-wide text-primary-400">Invite code</p>
                    </div>
                  </div>
                </>
              ) : (
                <>
                  <p className="mt-2 text-xs text-primary-500">
                    Work alone for now. Create a firm to share matters, roles and billing with colleagues.
                  </p>
                  <Link href="/firm" className="btn-primary mt-3 inline-flex items-center gap-2 py-2 text-xs">
                    <Building2 className="h-3.5 w-3.5" /> Create a firm
                  </Link>
                </>
              )}
            </div>

            <div className="rounded-2xl border border-primary-100 bg-white p-5">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-primary-900">Bar verification</h2>
                <Link href="/verification" className="text-[11px] font-medium text-primary-500 hover:text-primary-800">
                  Open
                </Link>
              </div>
              <div className="mt-2 flex items-start gap-2">
                <BadgeCheck className={`mt-0.5 h-4 w-4 ${verificationState === 'approved' ? 'text-emerald-600' : 'text-primary-300'}`} />
                <div>
                  <p className="text-xs font-semibold text-primary-900">
                    {verificationState === 'approved'
                      ? 'Verified lawyer'
                      : verificationState === 'pending'
                        ? 'Under review'
                        : verificationState === 'rejected'
                          ? 'Verification rejected'
                          : 'Not verified yet'}
                  </p>
                  <p className="mt-0.5 text-[11px] text-primary-500">
                    {verificationState === 'approved'
                      ? 'Your bar membership is confirmed. Your profile carries the verified badge.'
                      : verificationState === 'pending'
                        ? 'An administrator is checking your bar card against the roll.'
                        : 'Upload your bar card to unlock the verified badge and build client trust.'}
                  </p>
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-primary-100 bg-white p-5">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-primary-900">Client reviews</h2>
                <Link href={`/lawyers?u=${user.username}`} className="text-[11px] font-medium text-primary-500 hover:text-primary-800">
                  View profile
                </Link>
              </div>
              <div className="mt-2 flex items-end gap-2">
                <p className="text-2xl font-bold text-primary-900">{reviews?.average ?? 0}</p>
                <div className="pb-1">
                  <div className="flex items-center gap-0.5">
                    {[1, 2, 3, 4, 5].map((star) => (
                      <Star
                        key={star}
                        className={`h-3 w-3 ${star <= Math.round(reviews?.average || 0) ? 'fill-accent-400 text-accent-400' : 'text-primary-200'}`}
                      />
                    ))}
                  </div>
                  <p className="text-[10px] text-primary-400">
                    {reviews?.count || 0} review{reviews?.count === 1 ? '' : 's'}
                  </p>
                </div>
              </div>
              <p className="mt-2 text-[11px] text-primary-500">
                Only clients with a real matter can leave a verified review.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
