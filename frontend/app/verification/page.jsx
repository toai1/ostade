'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import {
  BadgeCheck,
  Check,
  Download,
  FileImage,
  Loader2,
  RefreshCw,
  ShieldCheck,
  ShieldX,
  Upload,
  X,
} from 'lucide-react'
import { api, downloadFile, getStoredUser, getToken } from '@/lib/api'
import { useI18n } from '@/lib/i18n'
import { localeFor } from '@/lib/locale'
import { dateLabel, dateTimeLabel, titleCase } from '@/lib/practice'
import StatusPill from '@/components/practice/StatusPill'
import { CopyButton, Empty, Field, INPUT, Notice, Section, SELECT, Spinner, Tabs, TEXTAREA } from '@/components/practice/PracticeUI'

export default function VerificationPage() {
  const router = useRouter()
  const { lang } = useI18n()
  const locale = localeFor(lang)

  const [user, setUser] = useState(null)
  const [booting, setBooting] = useState(true)
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [form, setForm] = useState({ bar_number: '', bar_association: '', expires_at: '' })
  const [submitting, setSubmitting] = useState(false)
  const [tab, setTab] = useState('status')
  const [queue, setQueue] = useState(null)
  const [queueStatus, setQueueStatus] = useState('pending')
  const [queueLoading, setQueueLoading] = useState(false)
  const [isAdmin, setIsAdmin] = useState(false)
  const [busy, setBusy] = useState('')
  const [note, setNote] = useState('')
  const fileRef = useRef(null)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const result = await api('/api/verification/me')
      setData(result)
      if (result.latest) {
        setForm((prev) => ({
          ...prev,
          bar_number: result.latest.bar_number || prev.bar_number,
          bar_association: result.latest.bar_association || prev.bar_association,
          expires_at: result.latest.expires_at ? String(result.latest.expires_at).slice(0, 10) : prev.expires_at,
        }))
      }
      setError('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  const loadQueue = useCallback(async (status) => {
    setQueueLoading(true)
    try {
      const result = await api(`/api/verification/admin/queue?status=${status}`)
      setQueue(result)
      setIsAdmin(true)
    } catch (err) {
      if (err.status === 403) {
        setIsAdmin(false)
        setQueue(null)
      } else {
        setError(err.message)
      }
    } finally {
      setQueueLoading(false)
    }
  }, [])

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
    setBooting(false)
    load()
    loadQueue('pending')
  }, [router, load, loadQueue])

  useEffect(() => {
    if (isAdmin && tab === 'admin') loadQueue(queueStatus)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [queueStatus, tab, isAdmin])

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    if (!form.bar_number.trim() || form.bar_number.trim().length < 2) {
      setError('Enter your bar registration number.')
      return
    }
    setSubmitting(true)
    try {
      const body = new FormData()
      body.append('bar_number', form.bar_number.trim())
      if (form.bar_association.trim()) body.append('bar_association', form.bar_association.trim())
      if (form.expires_at) body.append('expires_at', `${form.expires_at}T00:00:00`)
      const card = fileRef.current?.files?.[0]
      if (card) body.append('card', card)
      await api('/api/verification/submit', { method: 'POST', formData: body })
      if (fileRef.current) fileRef.current.value = ''
      setNotice('Submitted. An administrator will compare it with the roll.')
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const decide = async (item, decision) => {
    if (decision === 'reject' && !window.confirm(`Reject ${item.member?.full_name || item.bar_number}?`)) return
    setBusy(`${decision}-${item.id}`)
    setError('')
    try {
      const params = new URLSearchParams({ decision })
      if (note.trim()) params.set('note', note.trim())
      await api(`/api/verification/admin/${item.id}?${params}`, { method: 'POST' })
      setNotice(decision === 'approve' ? 'Verification approved.' : 'Verification rejected.')
      setNote('')
      await loadQueue(queueStatus)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  if (booting || !user) return <Spinner label="Opening verification…" />

  const latest = data?.latest
  const verified = data?.is_verified
  const expired = data?.expired
  const statusLabel = verified ? 'Verified' : expired ? 'Expired' : latest ? titleCase(latest.status) : 'Not submitted'
  const statusPill = verified ? 'approved' : expired ? 'expired' : latest?.status || 'pending'

  return (
    <div className="min-h-screen bg-gradient-hero py-8">
      <div className="container mx-auto max-w-4xl px-4">
        <div className="mb-5">
          <h1 className="font-serif text-2xl font-bold text-primary-900">Bar verification</h1>
          <p className="mt-0.5 text-sm text-primary-500">
            Prove your bar registration with your card or certificate. Verified lawyers are trusted across the network.
          </p>
        </div>

        <Notice tone="error" onClose={() => setError('')}>{error}</Notice>
        <Notice tone="success" onClose={() => setNotice('')}>{notice}</Notice>

        <div className="mb-4 rounded-2xl border border-primary-100 bg-white p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="flex items-start gap-3">
              <span className={`flex h-12 w-12 items-center justify-center rounded-xl ${verified ? 'bg-emerald-50 text-emerald-600' : 'bg-primary-800 text-accent-400'}`}>
                {verified ? <BadgeCheck className="h-6 w-6" /> : <ShieldCheck className="h-6 w-6" />}
              </span>
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusPill status={statusPill} label={statusLabel} />
                  {data?.verification_required ? (
                    <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-700">Required to post</span>
                  ) : null}
                </div>
                <p className="mt-1 text-xs text-primary-500">
                  {verified
                    ? 'Your profile shows the verified badge.'
                    : expired
                      ? 'Your verification expired. Submit a current card to keep posting.'
                      : latest
                        ? `Current submission: ${titleCase(latest.status)}.`
                        : 'No verification submitted yet.'}
                </p>
              </div>
            </div>
            {latest?.bar_number ? (
              <div className="rounded-xl bg-primary-50/60 px-3 py-2">
                <p className="text-[10px] uppercase tracking-wide text-primary-400">Bar number</p>
                <p className="mt-0.5 text-xs font-semibold text-primary-900" data-no-translate>{latest.bar_number}</p>
              </div>
            ) : null}
          </div>

          {latest ? (
            <div className="mt-4 grid gap-2 sm:grid-cols-3">
              <div className="rounded-xl bg-primary-50/60 px-3 py-2">
                <p className="text-[10px] uppercase tracking-wide text-primary-400">Bar association</p>
                <p className="mt-0.5 truncate text-xs font-medium text-primary-800">{latest.bar_association || '—'}</p>
              </div>
              <div className="rounded-xl bg-primary-50/60 px-3 py-2">
                <p className="text-[10px] uppercase tracking-wide text-primary-400">Submitted</p>
                <p className="mt-0.5 text-xs font-medium text-primary-800">{latest.created_at ? dateLabel(latest.created_at, locale) : '—'}</p>
              </div>
              <div className="rounded-xl bg-primary-50/60 px-3 py-2">
                <p className="text-[10px] uppercase tracking-wide text-primary-400">Expires</p>
                <p className="mt-0.5 text-xs font-medium text-primary-800">{latest.expires_at ? dateLabel(latest.expires_at, locale) : 'No expiry'}</p>
              </div>
            </div>
          ) : null}

          {latest?.note ? (
            <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-[11px] text-amber-900">
              <p className="font-semibold">Reviewer note</p>
              <p className="mt-0.5 whitespace-pre-line">{latest.note}</p>
            </div>
          ) : null}
        </div>

        {(isAdmin || (data?.history?.length || 0) > 0) ? (
          <div className="mb-4 rounded-2xl border border-primary-100 bg-white p-3">
            <Tabs
              value={tab}
              onChange={setTab}
              items={[
                { id: 'status', label: 'My verification', icon: ShieldCheck },
                ...(isAdmin ? [{ id: 'admin', label: 'Admin queue', icon: BadgeCheck, count: queue?.count }] : []),
              ]}
            />
          </div>
        ) : null}

        {tab === 'admin' && isAdmin ? (
          <Section
            title="Verification queue"
            subtitle="Check the card against the roll before approving."
            action={
              <select value={queueStatus} onChange={(e) => setQueueStatus(e.target.value)} className={`${SELECT} w-auto py-1.5 text-xs`}>
                <option value="pending">Pending</option>
                <option value="approved">Approved</option>
                <option value="rejected">Rejected</option>
                <option value="all">All</option>
              </select>
            }
          >
            <Field label="Decision note (optional)" className="mb-3">
              <input value={note} onChange={(e) => setNote(e.target.value)} className={INPUT} placeholder="Why this decision?" />
            </Field>
            {queueLoading ? (
              <Spinner label="Loading queue…" />
            ) : !queue?.items?.length ? (
              <Empty icon={BadgeCheck} title="Nothing in this queue" text="New submissions will appear here." />
            ) : (
              <div className="space-y-2">
                {queue.items.map((item) => (
                  <div key={item.id} className="rounded-xl border border-primary-100 px-3 py-2.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="flex h-9 w-9 items-center justify-center rounded-full bg-primary-800 text-[10px] font-bold text-accent-300">
                        {(item.member?.full_name || '?').slice(0, 2).toUpperCase()}
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="flex items-center gap-1.5 text-xs font-semibold text-primary-900" data-no-translate>
                          {item.member?.full_name}
                          {item.member?.is_verified ? <BadgeCheck className="h-3.5 w-3.5 text-emerald-500" /> : null}
                        </p>
                        <p className="truncate text-[10px] text-primary-400" data-no-translate>
                          {item.member?.email} · Bar {item.bar_number}
                          {item.bar_association ? ` · ${item.bar_association}` : ''}
                          {item.created_at ? ` · ${dateLabel(item.created_at, locale)}` : ''}
                        </p>
                      </div>
                      <StatusPill status={item.status} />
                      {item.has_card ? (
                        <button
                          type="button"
                          onClick={() => downloadFile(`/api/verification/${item.id}/card`, `bar-card-${item.id}`)}
                          className="inline-flex items-center gap-1 rounded-lg border border-primary-200 px-2.5 py-1.5 text-[11px] font-medium text-primary-700 hover:bg-primary-50"
                        >
                          <Download className="h-3.5 w-3.5" /> Card
                        </button>
                      ) : null}
                      {item.status === 'pending' ? (
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => decide(item, 'approve')}
                            disabled={busy === `approve-${item.id}`}
                            className="btn-primary inline-flex items-center gap-1 py-1.5 text-[11px] disabled:opacity-50"
                          >
                            {busy === `approve-${item.id}` ? <Loader2 className="h-3 w-3 animate-spin" /> : <Check className="h-3 w-3" />}
                            Approve
                          </button>
                          <button
                            type="button"
                            onClick={() => decide(item, 'reject')}
                            disabled={busy === `reject-${item.id}`}
                            className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-2.5 py-1.5 text-[11px] font-medium text-red-600 hover:bg-red-50 disabled:opacity-50"
                          >
                            {busy === `reject-${item.id}` ? <Loader2 className="h-3 w-3 animate-spin" /> : <X className="h-3 w-3" />}
                            Reject
                          </button>
                        </div>
                      ) : (
                        <span className="text-[10px] text-primary-400" data-no-translate>{item.reviewed_by || ''}</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Section>
        ) : (
          <div className="space-y-4">
            <Section
              title={latest ? 'Submit a new verification' : 'Submit your bar card'}
              subtitle="Upload a photo or scan of your bar card, certificate or an official attestation."
            >
              <form onSubmit={submit} className="grid gap-3 sm:grid-cols-2">
                <Field label="Bar registration number">
                  <input value={form.bar_number} onChange={(e) => setForm({ ...form, bar_number: e.target.value })} className={INPUT} placeholder="Your number on the roll" required />
                </Field>
                <Field label="Bar association">
                  <input value={form.bar_association} onChange={(e) => setForm({ ...form, bar_association: e.target.value })} className={INPUT} placeholder="Barreau d'Alger" />
                </Field>
                <Field label="Valid until (optional)">
                  <input type="date" value={form.expires_at} onChange={(e) => setForm({ ...form, expires_at: e.target.value })} className={INPUT} />
                </Field>
                <Field label="Card or certificate" hint="Up to 15 MB. An image or a PDF.">
                  <input ref={fileRef} type="file" accept="image/*,.pdf" className={INPUT} />
                </Field>
                <div className="sm:col-span-2 flex flex-wrap items-center justify-between gap-2">
                  <p className="flex items-center gap-1.5 text-[10px] text-primary-400">
                    <ShieldCheck className="h-3.5 w-3.5" /> The card is stored privately and only seen by administrators.
                  </p>
                  <button type="submit" disabled={submitting} className="btn-primary inline-flex items-center gap-2 py-2 text-sm disabled:opacity-50">
                    {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
                    Submit for review
                  </button>
                </div>
              </form>
            </Section>

            <Section title="Submission history">
              {(data?.history || []).length === 0 ? (
                <Empty icon={FileImage} title="No submissions" text="Your verification history will appear here." />
              ) : (
                <div className="space-y-2">
                  {data.history.map((row) => (
                    <div key={row.id} className="flex flex-wrap items-center gap-2 rounded-xl border border-primary-100 px-3 py-2.5">
                      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-50 text-primary-600">
                        {row.status === 'approved' ? <BadgeCheck className="h-4 w-4" /> : row.status === 'rejected' ? <ShieldX className="h-4 w-4" /> : <ShieldCheck className="h-4 w-4" />}
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="text-xs font-semibold text-primary-900" data-no-translate>
                          Bar {row.bar_number}{row.bar_association ? ` · ${row.bar_association}` : ''}
                        </p>
                        <p className="text-[10px] text-primary-400">
                          Submitted {row.created_at ? dateTimeLabel(row.created_at, locale) : '—'}
                          {row.reviewed_at ? ` · reviewed ${dateLabel(row.reviewed_at, locale)}` : ''}
                        </p>
                      </div>
                      <StatusPill status={row.status} />
                      {row.has_card ? (
                        <button
                          type="button"
                          onClick={() => downloadFile(`/api/verification/${row.id}/card`, `bar-card-${row.id}`)}
                          className="rounded-lg p-1.5 text-primary-500 hover:bg-primary-50 hover:text-primary-800"
                          title="Download card"
                        >
                          <Download className="h-4 w-4" />
                        </button>
                      ) : null}
                    </div>
                  ))}
                </div>
              )}
            </Section>

            <div className="rounded-2xl border border-primary-100 bg-white p-4 text-[11px] text-primary-500">
              <p className="flex items-center gap-1.5 font-semibold text-primary-800">
                <ShieldCheck className="h-4 w-4 text-emerald-600" /> Why verification matters
              </p>
              <ul className="mt-2 space-y-1">
                <li>· A verified lawyer can post and be listed with the verified badge.</li>
                <li>· Firms can see which members are verified and when their card expires.</li>
                <li>· Clients can trust that the bar number was checked against the roll.</li>
              </ul>
              <p className="mt-2 text-primary-400">
                Verification does not replace a licence check by the bar, and Ostade does not provide legal advice.
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
