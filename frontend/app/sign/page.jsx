'use client'

import { useCallback, useEffect, useState } from 'react'
import Link from 'next/link'
import {
  CheckCircle2,
  Download,
  FileSignature,
  FileText,
  Fingerprint,
  Loader2,
  Scale,
  ShieldCheck,
  ThumbsDown,
  XCircle,
} from 'lucide-react'
import { api } from '@/lib/api'
import { useI18n } from '@/lib/i18n'
import { localeFor } from '@/lib/locale'
import { dateLabel, dateTimeLabel, readParam } from '@/lib/practice'
import SignaturePad from '@/components/practice/SignaturePad'
import StatusPill from '@/components/practice/StatusPill'
import { Field, INPUT, Notice, Section, Spinner, TEXTAREA } from '@/components/practice/PracticeUI'

const API_BASE = process.env.NEXT_PUBLIC_API_URL || ''

export default function SignPage() {
  const { lang } = useI18n()
  const locale = localeFor(lang)

  const [token, setToken] = useState('')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [signerName, setSignerName] = useState('')
  const [signatureData, setSignatureData] = useState('')
  const [consent, setConsent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(null)
  const [declined, setDeclined] = useState(false)
  const [showDecline, setShowDecline] = useState(false)
  const [declineReason, setDeclineReason] = useState('')
  const [declineBusy, setDeclineBusy] = useState(false)

  const load = useCallback(async (value) => {
    setLoading(true)
    setError('')
    try {
      const result = await api(`/api/signatures/public/${value}`, { auth: false })
      setData(result)
      setSignerName(result.signature?.signer_name || '')
    } catch (err) {
      setData(null)
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    const value = readParam('t')
    if (!value) {
      setLoading(false)
      return
    }
    setToken(value)
    load(value)
  }, [load])

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    if (!signerName.trim() || signerName.trim().length < 2) {
      setError('Type your full name.')
      return
    }
    if (!signatureData) {
      setError('Draw your signature in the box above.')
      return
    }
    if (!consent) {
      setError('Please confirm that you agree to sign electronically.')
      return
    }
    setBusy(true)
    try {
      const result = await api(`/api/signatures/public/${token}/sign`, {
        method: 'POST',
        auth: false,
        body: { signer_name: signerName.trim(), signature_data: signatureData, consent: true },
      })
      setDone(result)
      await load(token)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const decline = async () => {
    setDeclineBusy(true)
    setError('')
    try {
      await api(`/api/signatures/public/${token}/decline`, {
        method: 'POST',
        auth: false,
        body: { reason: declineReason.trim() },
      })
      setDeclined(true)
      setShowDecline(false)
      await load(token)
    } catch (err) {
      setError(err.message)
    } finally {
      setDeclineBusy(false)
    }
  }

  if (loading) return <Spinner label="Opening the document…" />

  if (!token) {
    return (
      <PublicShell>
        <Section title="Signature">
          <p className="rounded-xl border border-dashed border-primary-200 bg-primary-50/40 px-4 py-8 text-center text-xs text-primary-500">
            This link is incomplete. Open the private link you received. It looks like /sign/?t=…
          </p>
        </Section>
      </PublicShell>
    )
  }

  if (error && !data) {
    return (
      <PublicShell>
        <Section title="Signature">
          <div className="rounded-xl border border-dashed border-primary-200 bg-primary-50/40 px-4 py-8 text-center">
            <XCircle className="mx-auto h-8 w-8 text-primary-300" />
            <p className="mt-2 text-sm font-semibold text-primary-800">This link is not valid</p>
            <p className="mt-1 text-xs text-primary-500">{error}</p>
          </div>
        </Section>
      </PublicShell>
    )
  }

  const signature = data.signature
  const pending = signature.status === 'pending' && !done && !declined
  const signed = signature.status === 'signed'

  return (
    <PublicShell>
      <Notice tone="error" onClose={() => setError('')}>{error}</Notice>

      <div className="rounded-2xl border border-primary-100 bg-white p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <StatusPill status={signature.status} />
              {data.matter ? (
                <span className="rounded-full border border-primary-100 bg-primary-50 px-2 py-0.5 text-[10px] font-semibold text-primary-600">
                  {data.matter.reference}
                </span>
              ) : null}
            </div>
            <h1 className="mt-2 font-serif text-2xl font-bold text-primary-900">{signature.title}</h1>
            <p className="mt-1 text-xs text-primary-500">
              Requested by {data.requested_by?.full_name || 'your lawyer'}
              {data.requested_by?.firm_name ? ` · ${data.requested_by.firm_name}` : ''}
            </p>
          </div>
          <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-[10px] font-semibold text-emerald-700">
            <ShieldCheck className="h-3 w-3" /> Secure link
          </span>
        </div>

        <div className="mt-4 grid gap-2 sm:grid-cols-3">
          <div className="rounded-xl bg-primary-50/60 px-3 py-2">
            <p className="text-[10px] uppercase tracking-wide text-primary-400">Signer</p>
            <p className="mt-0.5 truncate text-xs font-medium text-primary-800">{signature.signer_name}</p>
          </div>
          <div className="rounded-xl bg-primary-50/60 px-3 py-2">
            <p className="text-[10px] uppercase tracking-wide text-primary-400">Requested</p>
            <p className="mt-0.5 text-xs font-medium text-primary-800">{signature.created_at ? dateLabel(signature.created_at, locale) : '—'}</p>
          </div>
          <div className="rounded-xl bg-primary-50/60 px-3 py-2">
            <p className="text-[10px] uppercase tracking-wide text-primary-400">Link expires</p>
            <p className="mt-0.5 text-xs font-medium text-primary-800">{signature.expires_at ? dateLabel(signature.expires_at, locale) : 'No expiry'}</p>
          </div>
        </div>

        {data.document ? (
          <div className="mt-3 flex flex-wrap items-center gap-2 rounded-xl border border-primary-100 px-3 py-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary-50 text-primary-600">
              <FileText className="h-4 w-4" />
            </span>
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-semibold text-primary-900">{data.document.filename}</p>
              <p className="text-[10px] text-primary-400">The file’s bytes are part of the signed content hash.</p>
            </div>
            <a
              href={`${API_BASE}/api/signatures/public/${token}/document`}
              className="inline-flex items-center gap-1 rounded-lg border border-primary-200 px-2.5 py-1.5 text-[11px] font-medium text-primary-700 hover:bg-primary-50"
            >
              <Download className="h-3.5 w-3.5" /> Download
            </a>
          </div>
        ) : null}
      </div>

      {signature.body ? (
        <div className="mt-4">
          <Section title="Agreement" subtitle="Read this before signing.">
            <div className="max-h-[420px] overflow-y-auto whitespace-pre-line rounded-xl border border-primary-100 bg-primary-50/30 p-4 text-xs leading-relaxed text-primary-700">
              {signature.body}
            </div>
          </Section>
        </div>
      ) : null}

      {signed || done ? (
        <div className="mt-4 space-y-4">
          <div className="rounded-2xl border border-emerald-200 bg-white p-5">
            <div className="flex items-start gap-3">
              <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
                <CheckCircle2 className="h-6 w-6" />
              </span>
              <div className="min-w-0 flex-1">
                <h2 className="font-serif text-lg font-bold text-primary-900">Signed</h2>
                <p className="mt-0.5 text-xs text-primary-600">
                  {signature.signed_name || signerName} signed on{' '}
                  {signature.signed_at ? dateTimeLabel(signature.signed_at, locale) : dateTimeLabel(new Date().toISOString(), locale)}.
                </p>
                <p className="mt-2 break-all font-mono text-[10px] text-primary-400">{signature.content_hash}</p>
              </div>
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <a
                href={`${API_BASE}/api/signatures/public/${token}/certificate`}
                target="_blank"
                rel="noreferrer"
                className="btn-primary inline-flex items-center gap-1.5 py-2 text-xs"
              >
                <ShieldCheck className="h-3.5 w-3.5" /> View certificate
              </a>
              <Link href="/" className="btn-secondary inline-flex items-center gap-1.5 py-2 text-xs">
                <Scale className="h-3.5 w-3.5" /> Back to Ostade
              </Link>
            </div>
          </div>
          <p className="text-center text-[10px] text-primary-400">
            This is a simple electronic signature with an audit trail, not a qualified electronic signature.
          </p>
        </div>
      ) : declined || signature.status === 'declined' ? (
        <div className="mt-4">
          <Section title="Declined">
            <p className="text-xs text-primary-600">You declined to sign this document. The lawyer has been notified.</p>
            <Link href="/" className="btn-secondary mt-3 inline-flex py-2 text-sm">Back to Ostade</Link>
          </Section>
        </div>
      ) : signature.status !== 'pending' ? (
        <div className="mt-4">
          <Section title="This request is closed">
            <p className="text-xs text-primary-600">It is {signature.status}. Ask the lawyer to send a new link if you still need to sign.</p>
            <Link href="/" className="btn-secondary mt-3 inline-flex py-2 text-sm">Back to Ostade</Link>
          </Section>
        </div>
      ) : (
        <div className="mt-4 space-y-4">
          <Section title="Sign the document" subtitle="Draw your signature, type your name, and confirm your consent.">
            <form onSubmit={submit} className="space-y-4">
              <Field label="Your full name">
                <input value={signerName} onChange={(e) => setSignerName(e.target.value)} className={INPUT} placeholder="Type your full legal name" />
              </Field>

              <SignaturePad onChange={setSignatureData} disabled={busy} />

              <label className="flex items-start gap-2 rounded-xl border border-primary-100 bg-primary-50/40 p-3 text-[11px] text-primary-600">
                <input
                  type="checkbox"
                  checked={consent}
                  onChange={(e) => setConsent(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-primary-300"
                />
                <span>
                  I agree to sign this document electronically. I understand that my name, the time, my IP address
                  and browser are recorded in a certificate, and that this is a simple electronic signature, not a
                  qualified one.
                </span>
              </label>

              <div className="flex flex-wrap items-center justify-between gap-2">
                <button
                  type="button"
                  onClick={() => setShowDecline((value) => !value)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-white px-3 py-2 text-xs font-medium text-red-600 hover:bg-red-50"
                >
                  <ThumbsDown className="h-3.5 w-3.5" /> Decline to sign
                </button>
                <button type="submit" disabled={busy} className="btn-primary inline-flex items-center gap-2 py-2 text-sm disabled:opacity-50">
                  {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Fingerprint className="h-4 w-4" />}
                  Sign document
                </button>
              </div>
            </form>

            {showDecline ? (
              <div className="mt-3 rounded-xl border border-red-100 bg-red-50/50 p-3">
                <Field label="Reason (optional)">
                  <textarea
                    value={declineReason}
                    onChange={(e) => setDeclineReason(e.target.value)}
                    className={TEXTAREA}
                    placeholder="Tell the lawyer why you are not signing."
                  />
                </Field>
                <div className="mt-2 flex justify-end">
                  <button
                    type="button"
                    onClick={decline}
                    disabled={declineBusy}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-red-600 px-3 py-2 text-xs font-semibold text-white hover:bg-red-700 disabled:opacity-50"
                  >
                    {declineBusy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <XCircle className="h-3.5 w-3.5" />}
                    Confirm decline
                  </button>
                </div>
              </div>
            ) : null}
          </Section>

          <p className="flex items-center justify-center gap-1.5 text-center text-[10px] text-primary-400">
            <FileSignature className="h-3 w-3" /> Simple electronic signature with an audit trail.
          </p>
        </div>
      )}
    </PublicShell>
  )
}

function PublicShell({ children }) {
  return (
    <div className="min-h-screen bg-gradient-hero py-10">
      <div className="container mx-auto max-w-2xl px-4">
        <div className="mb-5 flex items-center justify-center gap-2">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary-900 text-accent-300">
            <Scale className="h-4 w-4" />
          </span>
          <div className="leading-none">
            <span className="block font-serif text-lg font-bold text-primary-950">Ostade</span>
            <span className="mt-0.5 block text-[8px] font-semibold uppercase tracking-[0.22em] text-accent-600">for lawyers</span>
          </div>
        </div>
        {children}
      </div>
    </div>
  )
}
