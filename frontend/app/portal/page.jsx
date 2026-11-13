'use client'

import { useCallback, useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import {
  Banknote,
  Briefcase,
  CalendarDays,
  CheckCircle2,
  ChevronRight,
  CreditCard,
  Download,
  ExternalLink,
  FileSignature,
  FileText,
  FolderOpen,
  Globe,
  Loader2,
  Mail,
  MapPin,
  Phone,
  ReceiptText,
  Scale,
  Send,
  ShieldCheck,
  Star,
  User,
} from 'lucide-react'
import { api } from '@/lib/api'
import { useI18n } from '@/lib/i18n'
import { localeFor } from '@/lib/locale'
import {
  categoryLabel,
  dateLabel,
  dateTimeLabel,
  eventTypeLabel,
  fileSize,
  money,
  readParam,
  titleCase,
} from '@/lib/practice'
import StatusPill from '@/components/practice/StatusPill'
import { Empty, Field, INPUT, Notice, Section, Spinner, Tabs, TEXTAREA } from '@/components/practice/PracticeUI'

const API_BASE = process.env.NEXT_PUBLIC_API_URL || ''

export default function PortalPage() {
  const { lang } = useI18n()
  const locale = localeFor(lang)

  const [token, setToken] = useState('')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [tab, setTab] = useState('overview')
  const [checkoutBusy, setCheckoutBusy] = useState('')
  const [checkoutInfo, setCheckoutInfo] = useState(null)
  const [rating, setRating] = useState(0)
  const [reviewBody, setReviewBody] = useState('')
  const [reviewBusy, setReviewBusy] = useState(false)
  const [reviewed, setReviewed] = useState(false)
  const [paid, setPaid] = useState(false)

  const load = useCallback(async (value) => {
    setLoading(true)
    setError('')
    try {
      const result = await api(`/api/clients/portal/${value}`, { auth: false })
      setData(result)
    } catch (err) {
      setData(null)
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    const value = readParam('t')
    setPaid(readParam('paid') === '1')
    if (!value) {
      setLoading(false)
      return
    }
    setToken(value)
    load(value)
  }, [load])

  const matter = data?.matter
  const lawyer = data?.lawyer

  const counts = useMemo(() => ({
    documents: data?.documents?.length || 0,
    events: data?.events?.length || 0,
    invoices: data?.invoices?.length || 0,
    signatures: data?.signatures?.length || 0,
  }), [data])

  const startCheckout = async (invoice) => {
    setCheckoutBusy(`checkout-${invoice.id}`)
    setCheckoutInfo(null)
    try {
      const result = await api(`/api/invoices/public/${token}/${invoice.id}/checkout`, {
        method: 'POST',
        auth: false,
      })
      if (result.configured && result.checkout_url) {
        window.open(result.checkout_url, '_blank', 'noopener')
      } else if (result.url && result.configured) {
        window.open(result.url, '_blank', 'noopener')
      } else {
        setCheckoutInfo({ invoiceId: invoice.id, ...result })
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setCheckoutBusy('')
    }
  }

  const submitReview = async (event) => {
    event.preventDefault()
    if (rating < 1) {
      setError('Choose a rating from 1 to 5 stars.')
      return
    }
    setReviewBusy(true)
    setError('')
    try {
      await api(`/api/clients/portal/${token}/review`, {
        method: 'POST',
        auth: false,
        body: { rating, body: reviewBody.trim() },
      })
      setReviewed(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setReviewBusy(false)
    }
  }

  if (loading) return <Spinner label="Opening your file…" />

  if (!token) {
    return (
      <div className="min-h-screen bg-gradient-hero py-12">
        <div className="container mx-auto max-w-xl px-4">
          <Section title="Client portal">
            <Empty
              icon={Globe}
              title="This link is incomplete"
              text="Open the private link your lawyer sent you. It looks like /portal/?t=…"
              action={<Link href="/" className="btn-secondary py-2 text-sm">Back to Ostade</Link>}
            />
          </Section>
        </div>
      </div>
    )
  }

  if (error || !matter) {
    return (
      <div className="min-h-screen bg-gradient-hero py-12">
        <div className="container mx-auto max-w-xl px-4">
          <Section title="Client portal">
            <Empty
              icon={Globe}
              title="This link is not active"
              text={error || 'Your lawyer may have disabled the portal, or the link was mistyped. Ask them for a new link.'}
              action={<Link href="/" className="btn-secondary py-2 text-sm">Back to Ostade</Link>}
            />
          </Section>
        </div>
      </div>
    )
  }

  const reviewOpen = ['closed', 'archived'].includes(matter.status)

  return (
    <div className="min-h-screen bg-gradient-hero py-8">
      <div className="container mx-auto max-w-4xl px-4">
        {paid ? (
          <div className="mb-4 flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
            <span className="flex-1">Payment received. Your invoice will be marked paid as soon as the provider confirms it.</span>
          </div>
        ) : null}

        <Notice tone="error" onClose={() => setError('')}>{error}</Notice>

        <div className="rounded-2xl border border-primary-100 bg-white p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <StatusPill status={matter.status} />
                <span className="rounded-full border border-primary-100 bg-primary-50 px-2 py-0.5 text-[10px] font-semibold text-primary-600">
                  {matter.reference}
                </span>
                <span className="text-[10px] font-semibold uppercase tracking-wide text-primary-400">
                  {categoryLabel(matter.category)}
                </span>
              </div>
              <h1 className="mt-2 font-serif text-2xl font-bold text-primary-900">{matter.title}</h1>
              <p className="mt-1 text-xs text-primary-500">
                Prepared by {lawyer?.full_name || 'your lawyer'}
                {lawyer?.firm_name ? ` · ${lawyer.firm_name}` : ''}
              </p>
            </div>
            <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-[10px] font-semibold text-emerald-700">
              <ShieldCheck className="h-3 w-3" /> Private link
            </span>
          </div>

          <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-4">
            {[
              { label: 'Documents', value: counts.documents, icon: FolderOpen },
              { label: 'Hearings', value: counts.events, icon: CalendarDays },
              { label: 'Invoices', value: counts.invoices, icon: ReceiptText },
              { label: 'To sign', value: counts.signatures, icon: FileSignature },
            ].map((stat) => (
              <div key={stat.label} className="rounded-xl bg-primary-50/60 px-3 py-2">
                <stat.icon className="h-3.5 w-3.5 text-primary-400" />
                <p className="mt-1 text-sm font-bold text-primary-900">{stat.value}</p>
                <p className="text-[10px] uppercase tracking-wide text-primary-400">{stat.label}</p>
              </div>
            ))}
          </div>

          {(lawyer?.email || lawyer?.phone) ? (
            <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-primary-100 pt-3">
              <span className="text-[10px] font-semibold uppercase tracking-wide text-primary-400">Contact</span>
              {lawyer?.email ? (
                <a href={`mailto:${lawyer.email}`} className="inline-flex items-center gap-1 rounded-lg border border-primary-200 px-2.5 py-1.5 text-[11px] font-medium text-primary-700 hover:bg-primary-50">
                  <Mail className="h-3.5 w-3.5" /> Email
                </a>
              ) : null}
              {lawyer?.phone ? (
                <a href={`tel:${lawyer.phone}`} className="inline-flex items-center gap-1 rounded-lg border border-primary-200 px-2.5 py-1.5 text-[11px] font-medium text-primary-700 hover:bg-primary-50">
                  <Phone className="h-3.5 w-3.5" /> Call
                </a>
              ) : null}
            </div>
          ) : null}
        </div>

        <div className="my-4 rounded-2xl border border-primary-100 bg-white p-3">
          <Tabs
            value={tab}
            onChange={setTab}
            items={[
              { id: 'overview', label: 'Overview', icon: Briefcase },
              { id: 'documents', label: 'Documents', icon: FolderOpen, count: counts.documents },
              { id: 'events', label: 'Hearings', icon: CalendarDays, count: counts.events },
              { id: 'invoices', label: 'Invoices', icon: ReceiptText, count: counts.invoices },
              { id: 'signatures', label: 'To sign', icon: FileSignature, count: counts.signatures },
            ]}
          />
        </div>

        {tab === 'overview' ? (
          <div className="space-y-4">
            <Section title="Your file" subtitle="What your lawyer has shared with you.">
              <dl className="grid gap-3 text-xs sm:grid-cols-2">
                <div>
                  <dt className="text-[10px] uppercase tracking-wide text-primary-400">Court</dt>
                  <dd className="mt-0.5 font-medium text-primary-800">{matter.court || '—'}</dd>
                </div>
                <div>
                  <dt className="text-[10px] uppercase tracking-wide text-primary-400">Case number</dt>
                  <dd className="mt-0.5 font-medium text-primary-800">{matter.case_number || '—'}</dd>
                </div>
                <div>
                  <dt className="text-[10px] uppercase tracking-wide text-primary-400">Opened</dt>
                  <dd className="mt-0.5 font-medium text-primary-800">{matter.opened_at ? dateLabel(matter.opened_at, locale) : '—'}</dd>
                </div>
                <div>
                  <dt className="text-[10px] uppercase tracking-wide text-primary-400">Last update</dt>
                  <dd className="mt-0.5 font-medium text-primary-800">{matter.updated_at ? dateTimeLabel(matter.updated_at, locale) : '—'}</dd>
                </div>
              </dl>
              {matter.description ? (
                <div className="mt-3 rounded-xl bg-primary-50/50 p-3">
                  <p className="text-[10px] uppercase tracking-wide text-primary-400">Description</p>
                  <p className="mt-1 whitespace-pre-line text-xs leading-relaxed text-primary-700">{matter.description}</p>
                </div>
              ) : null}
            </Section>

            <Section title="Recent activity">
              {(data.timeline || []).length === 0 ? (
                <Empty icon={FileText} title="Nothing shared yet" text="Updates appear here as your file progresses." />
              ) : (
                <ol className="relative space-y-3 border-s border-primary-100 ps-4">
                  {(data.timeline || []).map((item) => (
                    <li key={item.id} className="relative">
                      <span className="absolute -start-[21px] top-1.5 h-2.5 w-2.5 rounded-full border-2 border-white bg-primary-300" />
                      <p className="text-xs font-semibold text-primary-900">{item.title}</p>
                      {item.body ? <p className="mt-0.5 whitespace-pre-line text-[11px] text-primary-600">{item.body}</p> : null}
                      <p className="mt-1 text-[10px] text-primary-400">{dateTimeLabel(item.created_at, locale)}</p>
                    </li>
                  ))}
                </ol>
              )}
            </Section>
          </div>
        ) : tab === 'documents' ? (
          <Section title="Documents" subtitle="Only documents your lawyer chose to share appear here.">
            {(data.documents || []).length === 0 ? (
              <Empty icon={FolderOpen} title="No shared documents" text="Your lawyer has not shared any documents yet." />
            ) : (
              <ul className="space-y-2">
                {data.documents.map((doc) => (
                  <li key={doc.id} className="flex flex-wrap items-center gap-2 rounded-xl border border-primary-100 px-3 py-2.5">
                    <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary-50 text-primary-600">
                      <FileText className="h-4 w-4" />
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-xs font-semibold text-primary-900">{doc.filename}</p>
                      <p className="text-[10px] text-primary-400">
                        {titleCase(doc.kind)} · {fileSize(doc.size)} · {dateLabel(doc.created_at, locale)}
                      </p>
                    </div>
                    <a
                      href={`${API_BASE}/api/clients/portal/${token}/documents/${doc.id}/download`}
                      className="inline-flex items-center gap-1 rounded-lg border border-primary-200 px-2.5 py-1.5 text-[11px] font-medium text-primary-700 hover:bg-primary-50"
                    >
                      <Download className="h-3.5 w-3.5" /> Download
                    </a>
                  </li>
                ))}
              </ul>
            )}
          </Section>
        ) : tab === 'events' ? (
          <Section title="Upcoming hearings and appointments">
            {(data.events || []).length === 0 ? (
              <Empty icon={CalendarDays} title="Nothing scheduled" text="Upcoming court dates appear here." />
            ) : (
              <ul className="space-y-2">
                {data.events.map((event) => (
                  <li key={event.id} className="flex flex-wrap items-center gap-3 rounded-xl border border-primary-100 px-3 py-2.5">
                    <span className="flex h-10 w-10 shrink-0 flex-col items-center justify-center rounded-lg bg-primary-50 text-[10px] font-bold text-primary-700">
                      <CalendarDays className="h-3.5 w-3.5" />
                      {dateLabel(event.starts_at, locale, false).split(' ')[0]}
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-xs font-semibold text-primary-900">{event.title}</p>
                      <p className="text-[10px] text-primary-400">
                        {eventTypeLabel(event.type)} · {dateTimeLabel(event.starts_at, locale)}
                        {event.court ? ` · ${event.court}` : ''}
                        {event.room ? ` · ${event.room}` : ''}
                      </p>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Section>
        ) : tab === 'invoices' ? (
          <Section title="Invoices" subtitle="Settle manually by bank/CIB/Edahabia, or pay online when available.">
            {(data.invoices || []).length === 0 ? (
              <Empty icon={ReceiptText} title="No invoices" text="Invoices appear here when your lawyer issues one." />
            ) : (
              <div className="space-y-2">
                {data.invoices.map((invoice) => (
                  <div key={invoice.id} className="rounded-xl border border-primary-100 px-3 py-2.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary-50 text-primary-600">
                        <ReceiptText className="h-4 w-4" />
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="text-xs font-semibold text-primary-900">{invoice.number}</p>
                        <p className="text-[10px] text-primary-400">
                          {invoice.due_at ? `Due ${dateLabel(invoice.due_at, locale)}` : 'Due on receipt'}
                          {invoice.paid_at ? ` · paid ${dateLabel(invoice.paid_at, locale)}` : ''}
                        </p>
                      </div>
                      <span className="text-sm font-bold text-primary-900">{money(invoice.total, invoice.currency)}</span>
                      <StatusPill status={invoice.status} />
                      <a
                        href={`${API_BASE}/api/invoices/public/${token}/${invoice.id}/print`}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 rounded-lg border border-primary-200 px-2.5 py-1.5 text-[11px] font-medium text-primary-700 hover:bg-primary-50"
                      >
                        <ExternalLink className="h-3.5 w-3.5" /> View
                      </a>
                      {invoice.status !== 'paid' ? (
                        <button
                          type="button"
                          onClick={() => startCheckout(invoice)}
                          disabled={checkoutBusy === `checkout-${invoice.id}`}
                          className="btn-primary inline-flex items-center gap-1.5 py-1.5 text-[11px] disabled:opacity-50"
                        >
                          {checkoutBusy === `checkout-${invoice.id}` ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <CreditCard className="h-3.5 w-3.5" />}
                          Pay
                        </button>
                      ) : null}
                    </div>
                    {checkoutInfo?.invoiceId === invoice.id ? (
                      <div className="mt-2 rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-[11px] text-amber-900">
                        <p className="font-semibold">{checkoutInfo.configured ? 'Checkout ready' : 'Online payment is not available right now'}</p>
                        <p className="mt-1">{checkoutInfo.message || 'Use the payment details below and send the reference to your lawyer.'}</p>
                        {checkoutInfo.manual ? (
                          <div className="mt-1 space-y-0.5">
                            {checkoutInfo.manual.cib_account ? <p>CIB: {checkoutInfo.manual.cib_account}</p> : null}
                            {checkoutInfo.manual.edahabia_account ? <p>Edahabia: {checkoutInfo.manual.edahabia_account}</p> : null}
                            {checkoutInfo.manual.support_email ? <p>Support: {checkoutInfo.manual.support_email}</p> : null}
                          </div>
                        ) : null}
                      </div>
                    ) : null}
                  </div>
                ))}
              </div>
            )}
          </Section>
        ) : (
          <Section title="Documents waiting for your signature" subtitle="Open the secure signing page to review and sign.">
            {(data.signatures || []).length === 0 ? (
              <Empty icon={FileSignature} title="Nothing to sign" text="Your lawyer will send a link here when a document needs your signature." />
            ) : (
              <ul className="space-y-2">
                {data.signatures.map((signature) => (
                  <li key={signature.id} className="flex flex-wrap items-center gap-2 rounded-xl border border-primary-100 px-3 py-2.5">
                    <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary-50 text-primary-600">
                      <FileSignature className="h-4 w-4" />
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-xs font-semibold text-primary-900">{signature.title}</p>
                      <p className="text-[10px] text-primary-400">{dateLabel(signature.created_at, locale)}</p>
                    </div>
                    <StatusPill status={signature.status} />
                    <Link href={`/sign/?t=${signature.token}`} className="btn-primary inline-flex items-center gap-1.5 py-1.5 text-[11px]">
                      <Send className="h-3.5 w-3.5" /> Review &amp; sign
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </Section>
        )}

        {reviewOpen ? (
          <div className="mt-4">
            <Section
              title="Rate your lawyer"
              subtitle="This review is marked verified because it comes from a real file."
            >
              {reviewed ? (
                <div className="flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>Thank you. Your verified review has been published on your lawyer’s profile.</span>
                </div>
              ) : (
                <form onSubmit={submitReview} className="space-y-3">
                  <div className="flex items-center gap-1">
                    {[1, 2, 3, 4, 5].map((value) => (
                      <button
                        key={value}
                        type="button"
                        onClick={() => setRating(value)}
                        className="rounded-lg p-1 transition-transform hover:scale-110"
                        aria-label={`${value} star${value === 1 ? '' : 's'}`}
                      >
                        <Star className={`h-6 w-6 ${value <= rating ? 'fill-accent-400 text-accent-500' : 'text-primary-200'}`} />
                      </button>
                    ))}
                    <span className="ms-2 text-xs text-primary-500">{rating ? `${rating}/5` : 'Choose a rating'}</span>
                  </div>
                  <Field label="Your review (optional)">
                    <textarea
                      value={reviewBody}
                      onChange={(e) => setReviewBody(e.target.value)}
                      className={TEXTAREA}
                      placeholder="How was the communication, the clarity of the advice, the outcome?"
                    />
                  </Field>
                  <div className="flex justify-end">
                    <button type="submit" disabled={reviewBusy || rating < 1} className="btn-primary inline-flex items-center gap-2 py-2 text-xs disabled:opacity-50">
                      {reviewBusy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Star className="h-3.5 w-3.5" />}
                      Publish verified review
                    </button>
                  </div>
                </form>
              )}
            </Section>
          </div>
        ) : null}

        <p className="mt-5 flex items-center justify-center gap-1.5 text-center text-[10px] text-primary-400">
          <ShieldCheck className="h-3 w-3" /> This private page is shared by your lawyer. Do not forward the link.
        </p>
      </div>
    </div>
  )
}
