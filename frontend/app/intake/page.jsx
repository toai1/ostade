'use client'

import { useCallback, useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import {
  ArrowLeft,
  Briefcase,
  CalendarDays,
  CheckCircle2,
  ClipboardList,
  Loader2,
  Mail,
  MessageCircle,
  Phone,
  Scale,
  Send,
  ShieldCheck,
  User,
} from 'lucide-react'
import { api } from '@/lib/api'
import { useI18n } from '@/lib/i18n'
import { localeFor } from '@/lib/locale'
import {
  MATTER_CATEGORIES,
  categoryLabel,
  copyText,
  dateTimeLabel,
  readParam,
  titleCase,
} from '@/lib/practice'
import StatusPill from '@/components/practice/StatusPill'
import { CopyButton, Field, INPUT, Notice, Section, SELECT, Spinner, TEXTAREA } from '@/components/practice/PracticeUI'

const EMPTY = {
  name: '',
  email: '',
  phone: '',
  company: '',
  category: 'other',
  subject: '',
  description: '',
  urgency: 'normal',
  preferred_contact: 'email',
}

const URGENCIES = [
  { id: 'normal', label: 'Normal — within a few days' },
  { id: 'high', label: 'High — this week' },
  { id: 'urgent', label: 'Urgent — within 48 hours' },
]

export default function IntakePage() {
  const { lang } = useI18n()
  const locale = localeFor(lang)

  const [lawyerUsername, setLawyerUsername] = useState('')
  const [form, setForm] = useState(EMPTY)
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [statusToken, setStatusToken] = useState('')
  const [status, setStatus] = useState(null)
  const [loadingStatus, setLoadingStatus] = useState(false)
  const [copied, setCopied] = useState(false)

  const loadStatus = useCallback(async (token) => {
    setLoadingStatus(true)
    setError('')
    try {
      const data = await api(`/api/clients/intake/${token}`, { auth: false })
      setStatus(data)
    } catch (err) {
      setStatus(null)
      setError(err.message)
    } finally {
      setLoadingStatus(false)
    }
  }, [])

  useEffect(() => {
    const token = readParam('t')
    const link = readParam('l')
    if (token) {
      setStatusToken(token)
      loadStatus(token)
      return
    }
    if (link) setLawyerUsername(link.replace(/^@/, ''))
  }, [loadStatus])

  const set = (key) => (event) => setForm((prev) => ({ ...prev, [key]: event.target.value }))

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    const username = (lawyerUsername || '').trim().replace(/^@/, '')
    if (!username) {
      setError('This form needs the lawyer’s Ostade username. Ask them for their personal intake link.')
      return
    }
    if (!form.name.trim() || form.name.trim().length < 2) {
      setError('Please enter your name.')
      return
    }
    if (!form.email.trim() && !form.phone.trim()) {
      setError('Add an email address or a phone number so the lawyer can reply.')
      return
    }
    if (form.subject.trim().length < 4) {
      setError('Describe your request in a few words.')
      return
    }
    setSending(true)
    try {
      const data = await api('/api/clients/intake', {
        method: 'POST',
        auth: false,
        body: { lawyer_username: username, ...form },
      })
      setResult(data)
      setStatusToken(data.request.token)
      setForm(EMPTY)
    } catch (err) {
      setError(err.message)
    } finally {
      setSending(false)
    }
  }

  const copyStatus = async () => {
    const url = `${window.location.origin}/intake/?t=${statusToken}`
    const ok = await copyText(url)
    if (ok) {
      setCopied(true)
      setTimeout(() => setCopied(false), 1800)
    }
  }

  const statusUrl = useMemo(
    () => (typeof window === 'undefined' ? '' : `${window.location.origin}/intake/?t=${statusToken}`),
    [statusToken],
  )

  if (statusToken && loadingStatus && !status) {
    return <Spinner label="Opening your request…" />
  }

  if (statusToken) {
    const request = status?.request
    return (
      <div className="min-h-screen bg-gradient-hero py-10">
        <div className="container mx-auto max-w-2xl px-4">
          <div className="mb-5 rounded-2xl border border-primary-100 bg-white p-5">
            <div className="flex items-start gap-3">
              <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary-800 text-accent-400">
                <ClipboardList className="h-5 w-5" />
              </span>
              <div className="min-w-0 flex-1">
                <h1 className="font-serif text-xl font-bold text-primary-900">Your request</h1>
                <p className="mt-0.5 text-xs text-primary-500">
                  Keep this private link. Anyone with it can see the status of your request.
                </p>
              </div>
            </div>
            {status?.lawyer ? (
              <p className="mt-3 rounded-xl bg-primary-50/60 px-3 py-2 text-xs text-primary-600">
                Sent to <span className="font-semibold text-primary-900" data-no-translate>{status.lawyer.full_name}</span>
                {status.lawyer.firm_name ? ` · ${status.lawyer.firm_name}` : ''}
              </p>
            ) : null}
          </div>

          <Notice tone="error" onClose={() => setError('')}>{error}</Notice>

          {!request ? (
            <Section title="Request not found">
              <p className="text-xs text-primary-500">
                This link may have expired or been mistyped. Ask the lawyer for a new intake link.
              </p>
              <Link href="/" className="btn-secondary mt-3 inline-flex py-2 text-sm">Back to Ostade</Link>
            </Section>
          ) : (
            <div className="space-y-4">
              <div className="rounded-2xl border border-primary-100 bg-white p-5">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusPill status={request.status} />
                      <span className="text-[10px] font-semibold uppercase tracking-wide text-primary-400">
                        {categoryLabel(request.category)}
                      </span>
                      <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold uppercase text-amber-700">
                        {request.urgency}
                      </span>
                    </div>
                    <h2 className="mt-2 font-serif text-lg font-bold text-primary-900">{request.subject}</h2>
                    <p className="mt-1 text-[11px] text-primary-400">
                      Submitted {dateTimeLabel(request.created_at, locale)}
                    </p>
                  </div>
                </div>

                {request.description ? (
                  <div className="mt-3 rounded-xl border border-primary-100 p-3">
                    <p className="text-[10px] uppercase tracking-wide text-primary-400">What you described</p>
                    <p className="mt-1 whitespace-pre-line text-xs leading-relaxed text-primary-700">{request.description}</p>
                  </div>
                ) : null}

                <div className="mt-3 grid gap-2 sm:grid-cols-3">
                  {[
                    { icon: User, label: 'Name', value: request.name },
                    { icon: Mail, label: 'Email', value: request.email || '—' },
                    { icon: Phone, label: 'Phone', value: request.phone || '—' },
                  ].map((item) => (
                    <div key={item.label} className="rounded-xl bg-primary-50/60 px-3 py-2">
                      <p className="flex items-center gap-1 text-[10px] uppercase tracking-wide text-primary-400">
                        <item.icon className="h-3 w-3" /> {item.label}
                      </p>
                      <p className="mt-0.5 truncate text-xs font-medium text-primary-800">{item.value}</p>
                    </div>
                  ))}
                </div>

                {request.lawyer_note ? (
                  <div className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
                    <p className="flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wide text-emerald-600">
                      <MessageCircle className="h-3 w-3" /> Message from your lawyer
                    </p>
                    <p className="mt-1 whitespace-pre-line">{request.lawyer_note}</p>
                  </div>
                ) : null}

                <div className="mt-4 flex flex-wrap items-center gap-2">
                  <CopyButton value={statusUrl} label={copied ? 'Copied' : 'Copy status link'} />
                  {status?.lawyer?.username ? (
                    <Link href={`/intake/?l=${status.lawyer.username}`} className="btn-secondary inline-flex items-center gap-1.5 py-2 text-xs">
                      <Send className="h-3.5 w-3.5" /> Send another request
                    </Link>
                  ) : null}
                </div>
              </div>

              <Section title="What happens next" subtitle="A simple, private process.">
                <ol className="space-y-3">
                  {[
                    { title: 'The lawyer reviews your request', text: 'They check for conflicts and decide whether they can take the file.' },
                    { title: 'You are contacted directly', text: 'They reply using the email or phone number you provided.' },
                    { title: 'The file is opened', text: 'If accepted, you receive a private portal link to follow documents, hearings and invoices.' },
                  ].map((step, index) => (
                    <li key={step.title} className="flex gap-3">
                      <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary-800 text-[10px] font-bold text-accent-300">
                        {index + 1}
                      </span>
                      <div>
                        <p className="text-xs font-semibold text-primary-900">{step.title}</p>
                        <p className="text-[11px] text-primary-500">{step.text}</p>
                      </div>
                    </li>
                  ))}
                </ol>
              </Section>
            </div>
          )}
        </div>
      </div>
    )
  }

  if (result) {
    return (
      <div className="min-h-screen bg-gradient-hero py-10">
        <div className="container mx-auto max-w-xl px-4">
          <div className="rounded-2xl border border-emerald-200 bg-white p-6 text-center">
            <span className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-600">
              <CheckCircle2 className="h-7 w-7" />
            </span>
            <h1 className="mt-3 font-serif text-xl font-bold text-primary-900">Request sent</h1>
            <p className="mt-1 text-xs leading-relaxed text-primary-600">{result.message}</p>
            <div className="mt-4 rounded-xl border border-primary-100 bg-primary-50/40 p-3 text-left">
              <p className="text-[10px] uppercase tracking-wide text-primary-400">Your private status link</p>
              <p className="mt-1 break-all text-[11px] font-medium text-primary-700">{statusUrl}</p>
              <div className="mt-2 flex justify-end">
                <CopyButton value={statusUrl} label={copied ? 'Copied' : 'Copy link'} />
              </div>
            </div>
            <div className="mt-4 flex justify-center gap-2">
              <button type="button" onClick={copyStatus} className="btn-primary inline-flex items-center gap-1.5 py-2 text-sm">
                <ShieldCheck className="h-4 w-4" /> Save the link
              </button>
              <Link href={`/intake/?t=${statusToken}`} className="btn-secondary inline-flex items-center gap-1.5 py-2 text-sm">
                View status
              </Link>
            </div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-hero py-10">
      <div className="container mx-auto max-w-3xl px-4">
        <div className="mb-5 rounded-2xl border border-primary-100 bg-white p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="flex items-start gap-3">
              <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary-800 text-accent-400">
                <Scale className="h-5 w-5" />
              </span>
              <div>
                <h1 className="font-serif text-xl font-bold text-primary-900">Request a consultation</h1>
                <p className="mt-0.5 text-xs text-primary-500">
                  {lawyerUsername ? (
                    <>
                      Send a confidential request to <span className="font-semibold text-primary-800" data-no-translate>@{lawyerUsername}</span>.
                    </>
                  ) : (
                    'Send a confidential request to a lawyer.'
                  )}
                </p>
              </div>
            </div>
            <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-1 text-[10px] font-semibold text-emerald-700">
              <ShieldCheck className="h-3 w-3" /> Private
            </span>
          </div>
        </div>

        <Notice tone="error" onClose={() => setError('')}>{error}</Notice>

        <Section
          title="Tell the lawyer what you need"
          subtitle="Only the lawyer and their firm can read this. Do not include passwords or card numbers."
        >
          <form onSubmit={submit} className="space-y-4">
            {!lawyerUsername ? (
              <Field label="Lawyer’s Ostade username" hint="For example: karim.benali">
                <input
                  value={lawyerUsername}
                  onChange={(e) => setLawyerUsername(e.target.value)}
                  className={INPUT}
                  placeholder="username"
                  required
                />
              </Field>
            ) : null}

            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="Your name">
                <input value={form.name} onChange={set('name')} className={INPUT} placeholder="Full name" required />
              </Field>
              <Field label="Company (optional)">
                <input value={form.company} onChange={set('company')} className={INPUT} placeholder="Company or organisation" />
              </Field>
              <Field label="Email">
                <input type="email" value={form.email} onChange={set('email')} className={INPUT} placeholder="you@example.com" />
              </Field>
              <Field label="Phone">
                <input value={form.phone} onChange={set('phone')} className={INPUT} placeholder="+213…" />
              </Field>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="Area of law">
                <select value={form.category} onChange={set('category')} className={SELECT}>
                  {MATTER_CATEGORIES.map((category) => (
                    <option key={category.id} value={category.id}>{category.label}</option>
                  ))}
                </select>
              </Field>
              <Field label="How urgent is it?">
                <select value={form.urgency} onChange={set('urgency')} className={SELECT}>
                  {URGENCIES.map((urgency) => (
                    <option key={urgency.id} value={urgency.id}>{urgency.label}</option>
                  ))}
                </select>
              </Field>
            </div>

            <Field label="Subject">
              <input
                value={form.subject}
                onChange={set('subject')}
                className={INPUT}
                placeholder="One line: what is the matter about?"
                required
              />
            </Field>

            <Field label="What happened?">
              <textarea
                value={form.description}
                onChange={set('description')}
                className={TEXTAREA}
                rows={6}
                placeholder="Facts, dates, the other party, what you would like the lawyer to do…"
              />
            </Field>

            <Field label="Preferred contact">
              <div className="flex flex-wrap gap-2">
                {[
                  { id: 'email', label: 'Email', icon: Mail },
                  { id: 'phone', label: 'Phone', icon: Phone },
                  { id: 'whatsapp', label: 'WhatsApp', icon: MessageCircle },
                ].map((option) => (
                  <button
                    key={option.id}
                    type="button"
                    onClick={() => setForm((prev) => ({ ...prev, preferred_contact: option.id }))}
                    className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-medium transition-colors ${
                      form.preferred_contact === option.id
                        ? 'border-primary-800 bg-primary-800 text-white'
                        : 'border-primary-200 bg-white text-primary-600 hover:bg-primary-50'
                    }`}
                  >
                    <option.icon className="h-3.5 w-3.5" /> {option.label}
                  </button>
                ))}
              </div>
            </Field>

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-primary-100 pt-3">
              <p className="flex items-center gap-1.5 text-[10px] text-primary-400">
                <ShieldCheck className="h-3.5 w-3.5" /> Your request is stored privately for this lawyer.
              </p>
              <button type="submit" disabled={sending} className="btn-primary inline-flex items-center gap-2 py-2 text-sm disabled:opacity-50">
                {sending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                Send request
              </button>
            </div>
          </form>
        </Section>

        <p className="mt-4 text-center text-[11px] text-primary-400">
          Already sent a request?{' '}
          <Link href="/intake/" className="font-medium text-primary-600 hover:underline">Open your status link</Link>
          {' '}or find your lawyer in the{' '}
          <Link href="/directory" className="font-medium text-primary-600 hover:underline">directory</Link>.
        </p>
      </div>
    </div>
  )
}
