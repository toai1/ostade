'use client'

import { useCallback, useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import {
  ArrowLeft,
  Check,
  ChevronRight,
  Copy,
  ExternalLink,
  FileSignature,
  FileText,
  Fingerprint,
  Link2,
  Loader2,
  Plus,
  Search,
  Send,
  ShieldCheck,
  X,
} from 'lucide-react'
import { api, getStoredUser, getToken } from '@/lib/api'
import { useI18n } from '@/lib/i18n'
import { localeFor } from '@/lib/locale'
import { copyText, dateLabel, dateTimeLabel, publicBase, titleCase } from '@/lib/practice'
import StatusPill from '@/components/practice/StatusPill'
import { CopyButton, Empty, Field, INPUT, Notice, Section, SELECT, Spinner, TEXTAREA } from '@/components/practice/PracticeUI'

const STATUS_FILTERS = ['pending', 'signed', 'declined', 'cancelled', 'expired']

export default function SignaturesPage() {
  const router = useRouter()
  const { lang } = useI18n()
  const locale = localeFor(lang)

  const [user, setUser] = useState(null)
  const [booting, setBooting] = useState(true)
  const [signatures, setSignatures] = useState([])
  const [matters, setMatters] = useState([])
  const [documents, setDocuments] = useState([])
  const [filter, setFilter] = useState('')
  const [selectedId, setSelectedId] = useState(null)
  const [detail, setDetail] = useState(null)
  const [showCreate, setShowCreate] = useState(false)
  const [form, setForm] = useState({
    title: '',
    body: '',
    signer_name: '',
    signer_email: '',
    matter_id: '',
    document_id: '',
    expires_in_days: '',
  })
  const [created, setCreated] = useState(null)
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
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
    const idParam = params.get('s')
    if (idParam && /^\d+$/.test(idParam)) setSelectedId(Number(idParam))
    if (params.get('new') === '1') {
      setShowCreate(true)
      const matterParam = params.get('matter')
      if (matterParam) setForm((prev) => ({ ...prev, matter_id: matterParam }))
    }
    setBooting(false)
  }, [router])

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [list, matterData] = await Promise.all([
        api(`/api/signatures${filter ? `?status=${filter}` : ''}`),
        api('/api/matters?limit=300'),
      ])
      setSignatures(list.signatures || [])
      setMatters(matterData.matters || [])
      setError('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [filter])

  useEffect(() => {
    if (user) load()
  }, [user, load])

  useEffect(() => {
    if (!selectedId) {
      setDetail(null)
      return
    }
    let active = true
    api(`/api/signatures/${selectedId}`)
      .then((data) => {
        if (active) setDetail(data)
      })
      .catch((err) => setError(err.message))
    return () => {
      active = false
    }
  }, [selectedId])

  useEffect(() => {
    if (!showCreate || !form.matter_id) {
      setDocuments([])
      return
    }
    api(`/api/matters/${form.matter_id}/documents`)
      .then((data) => setDocuments(data.documents || []))
      .catch(() => setDocuments([]))
  }, [showCreate, form.matter_id])

  const syncUrl = (params) => {
    const next = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== '' && value !== null && value !== undefined) next.set(key, value)
    })
    const suffix = next.toString()
    window.history.replaceState({}, '', `/signatures${suffix ? `?${suffix}` : ''}`)
  }

  const openSignature = (id) => {
    setSelectedId(id)
    setShowCreate(false)
    setCreated(null)
    syncUrl({ s: id })
  }

  const closeDetail = () => {
    setSelectedId(null)
    setDetail(null)
    syncUrl({})
  }

  const openCreate = () => {
    setForm({ title: '', body: '', signer_name: '', signer_email: '', matter_id: '', document_id: '', expires_in_days: '' })
    setShowCreate(true)
    setSelectedId(null)
    setCreated(null)
    syncUrl({ new: 1 })
  }

  const createSignature = async (event) => {
    event.preventDefault()
    setSaving(true)
    setError('')
    try {
      const body = {
        title: form.title.trim(),
        body: form.body.trim(),
        signer_name: form.signer_name.trim(),
        signer_email: form.signer_email.trim(),
        matter_id: form.matter_id ? Number(form.matter_id) : null,
        document_id: form.document_id ? Number(form.document_id) : null,
        expires_in_days: form.expires_in_days ? Number(form.expires_in_days) : null,
      }
      const data = await api('/api/signatures', { method: 'POST', body })
      setCreated(data)
      setNotice('Signature request created. Copy the link or let Ostade email it to the signer.')
      await load()
      syncUrl({ s: data.signature.id })
      setSelectedId(data.signature.id)
      setShowCreate(false)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const cancelSignature = async (signature) => {
    if (!window.confirm(`Cancel the request “${signature.title}”?`)) return
    setBusy(`cancel-${signature.id}`)
    try {
      await api(`/api/signatures/${signature.id}/cancel`, { method: 'POST' })
      setNotice('Signature request cancelled.')
      await load()
      if (selectedId === signature.id) {
        const data = await api(`/api/signatures/${signature.id}`)
        setDetail(data)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const copyLink = async (token) => {
    const ok = await copyText(`${publicBase()}/sign/?t=${token}`)
    if (ok) setNotice('Signing link copied.')
  }

  const visible = useMemo(() => signatures, [signatures])

  if (booting || !user) return <Spinner label="Opening signatures…" />

  const pending = signatures.filter((row) => row.status === 'pending').length
  const signed = signatures.filter((row) => row.status === 'signed').length

  return (
    <div className="min-h-screen bg-gradient-hero py-8">
      <div className="container mx-auto max-w-6xl px-4">
        <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="font-serif text-2xl font-bold text-primary-900">Signatures</h1>
            <p className="mt-0.5 text-sm text-primary-500">
              Send engagement letters, retainers and settlements. Every signature keeps a SHA-256 certificate and audit trail.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {selectedId ? (
              <button type="button" onClick={closeDetail} className="btn-secondary inline-flex items-center gap-2 py-2 text-sm">
                <ArrowLeft className="h-4 w-4" /> All requests
              </button>
            ) : null}
            <button type="button" onClick={openCreate} className="btn-primary inline-flex items-center gap-2 py-2 text-sm">
              <Plus className="h-4 w-4" /> New request
            </button>
          </div>
        </div>

        <Notice tone="error" onClose={() => setError('')}>{error}</Notice>
        <Notice tone="success" onClose={() => setNotice('')}>{notice}</Notice>

        <div className="mb-5 grid gap-3 sm:grid-cols-3">
          {[
            { label: 'Pending', value: pending, tone: 'amber' },
            { label: 'Signed', value: signed, tone: 'emerald' },
            { label: 'All requests', value: signatures.length, tone: 'primary' },
          ].map((stat) => (
            <div key={stat.label} className="rounded-2xl border border-primary-100 bg-white p-4">
              <p className="text-[10px] uppercase tracking-wide text-primary-400">{stat.label}</p>
              <p className="mt-1 text-2xl font-bold text-primary-900">{stat.value}</p>
            </div>
          ))}
        </div>

        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-1 rounded-xl border border-primary-100 bg-primary-50/60 p-1">
            <button
              type="button"
              onClick={() => setFilter('')}
              className={`rounded-lg px-2.5 py-1 text-[11px] font-semibold ${!filter ? 'bg-white text-primary-900 shadow-sm' : 'text-primary-500 hover:text-primary-800'}`}
            >
              All
            </button>
            {STATUS_FILTERS.map((status) => (
              <button
                key={status}
                type="button"
                onClick={() => setFilter(status)}
                className={`rounded-lg px-2.5 py-1 text-[11px] font-semibold ${filter === status ? 'bg-white text-primary-900 shadow-sm' : 'text-primary-500 hover:text-primary-800'}`}
              >
                {titleCase(status)}
              </button>
            ))}
          </div>
          {created ? (
            <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-[11px] text-emerald-800">
              <Check className="h-3.5 w-3.5" />
              Link ready
              <CopyButton value={created.link} label="Copy" />
            </div>
          ) : null}
        </div>

        {showCreate ? (
          <Section
            title="New signature request"
            subtitle="The content is hashed when the request is created. If it changes, signing is refused."
            className="mb-5"
            action={<button type="button" onClick={() => { setShowCreate(false); syncUrl({}) }} className="rounded-lg p-1.5 text-primary-400 hover:bg-primary-50 hover:text-primary-700"><X className="h-4 w-4" /></button>}
          >
            <form onSubmit={createSignature} className="grid gap-3 sm:grid-cols-2">
              <Field label="Title" className="sm:col-span-2">
                <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className={INPUT} placeholder="Engagement letter, retainer agreement, settlement…" required />
              </Field>
              <Field label="Signer name">
                <input value={form.signer_name} onChange={(e) => setForm({ ...form, signer_name: e.target.value })} className={INPUT} placeholder="Client full name" required />
              </Field>
              <Field label="Signer email">
                <input type="email" value={form.signer_email} onChange={(e) => setForm({ ...form, signer_email: e.target.value })} className={INPUT} placeholder="client@example.com" />
              </Field>
              <Field label="Matter (optional)">
                <select value={form.matter_id} onChange={(e) => setForm({ ...form, matter_id: e.target.value, document_id: '' })} className={SELECT}>
                  <option value="">No matter</option>
                  {matters.map((matter) => <option key={matter.id} value={matter.id}>{matter.reference} · {matter.title}</option>)}
                </select>
              </Field>
              <Field label="Attach a document (optional)" hint="The document's bytes are included in the content hash.">
                <select value={form.document_id} onChange={(e) => setForm({ ...form, document_id: e.target.value })} className={SELECT} disabled={!form.matter_id}>
                  <option value="">{form.matter_id ? 'No document' : 'Choose a matter first'}</option>
                  {documents.map((doc) => <option key={doc.id} value={doc.id}>{doc.filename}</option>)}
                </select>
              </Field>
              <Field label="Link validity (days)">
                <input type="number" min="1" max="365" value={form.expires_in_days} onChange={(e) => setForm({ ...form, expires_in_days: e.target.value })} className={INPUT} placeholder="14" />
              </Field>
              <Field label="Agreement text" className="sm:col-span-2" hint="The signer reads this before signing. Keep the operative clauses here.">
                <textarea value={form.body} onChange={(e) => setForm({ ...form, body: e.target.value })} className={TEXTAREA} placeholder="The client agrees to the fee schedule and the scope of representation described in this letter…" />
              </Field>
              <div className="sm:col-span-2 flex flex-wrap items-center justify-between gap-2">
                <p className="text-[10px] text-primary-400">
                  Simple electronic signature with an audit trail, not a qualified signature.
                </p>
                <button type="submit" disabled={saving} className="btn-primary inline-flex items-center gap-2 py-2 text-sm disabled:opacity-50">
                  {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                  Create &amp; send
                </button>
              </div>
            </form>
          </Section>
        ) : null}

        {selectedId ? (
          <SignatureDetail
            detail={detail}
            locale={locale}
            busy={busy}
            onCancel={cancelSignature}
            onCopy={copyLink}
          />
        ) : (
          <Section
            title="All signature requests"
            action={
              <div className="relative">
                <Search className="pointer-events-none absolute start-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-primary-300" />
                <input placeholder="Search…" disabled className={`${INPUT} w-40 py-1.5 ps-8 text-xs opacity-50`} />
              </div>
            }
          >
            {loading ? (
              <Spinner label="Loading signature requests…" />
            ) : visible.length === 0 ? (
              <Empty
                icon={FileSignature}
                title="No signature requests yet"
                text="Create a request, copy the link, and let the client sign from any device."
                action={<button type="button" onClick={openCreate} className="btn-primary inline-flex items-center gap-1.5 py-2 text-xs"><Plus className="h-3.5 w-3.5" /> New request</button>}
              />
            ) : (
              <div className="space-y-2">
                {visible.map((signature) => (
                  <div key={signature.id} className="flex flex-wrap items-center gap-2 rounded-xl border border-primary-100 px-3 py-2.5">
                    <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary-50 text-primary-600"><FileSignature className="h-4 w-4" /></span>
                    <button type="button" onClick={() => openSignature(signature.id)} className="min-w-0 flex-1 text-left">
                      <p className="truncate text-xs font-semibold text-primary-900 hover:underline">{signature.title}</p>
                      <p className="truncate text-[10px] text-primary-400">
                        {signature.signer_name}
                        {signature.signer_email ? ` · ${signature.signer_email}` : ''}
                        {signature.created_at ? ` · ${dateLabel(signature.created_at, locale)}` : ''}
                      </p>
                    </button>
                    <StatusPill status={signature.status} />
                    {signature.token ? <CopyButton value={`${publicBase()}/sign/?t=${signature.token}`} label="Link" /> : null}
                    <button type="button" onClick={() => openSignature(signature.id)} className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-primary-500 hover:text-primary-800">
                      Open <ChevronRight className="h-3 w-3" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </Section>
        )}
      </div>
    </div>
  )
}

function SignatureDetail({ detail, locale, busy, onCancel, onCopy }) {
  if (!detail) return <Section><Spinner label="Loading request…" /></Section>
  const signature = detail.signature
  const link = detail.link || (signature.token ? `${publicBase()}/sign/?t=${signature.token}` : '')
  return (
    <div className="space-y-4">
      <div className="rounded-2xl border border-primary-100 bg-white p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <StatusPill status={signature.status} />
              {signature.matter_id ? (
                <Link href={`/matters?m=${signature.matter_id}`} className="rounded-full border border-primary-100 bg-primary-50 px-2 py-0.5 text-[10px] font-semibold text-primary-600 hover:bg-primary-100">
                  Matter #{signature.matter_id}
                </Link>
              ) : null}
            </div>
            <h2 className="mt-2 font-serif text-xl font-bold text-primary-900">{signature.title}</h2>
            <p className="mt-1 text-xs text-primary-500">
              For {signature.signer_name}
              {signature.signer_email ? ` · ${signature.signer_email}` : ''}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {signature.token ? <CopyButton value={link} label="Copy signing link" /> : null}
            {signature.status === 'signed' && signature.token ? (
              <a href={`/api/signatures/public/${signature.token}/certificate`} target="_blank" rel="noreferrer" className="btn-secondary inline-flex items-center gap-1.5 py-2 text-xs">
                <ShieldCheck className="h-3.5 w-3.5" /> Certificate
              </a>
            ) : null}
            {signature.status === 'pending' ? (
              <button type="button" onClick={() => onCancel(signature)} disabled={busy === `cancel-${signature.id}`} className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-white px-3 py-2 text-xs font-medium text-red-600 hover:bg-red-50 disabled:opacity-50">
                Cancel request
              </button>
            ) : null}
          </div>
        </div>

        <div className="mt-4 grid gap-2 sm:grid-cols-2">
          <div className="rounded-xl bg-primary-50/60 px-3 py-2">
            <p className="text-[10px] uppercase tracking-wide text-primary-400">Created</p>
            <p className="mt-0.5 text-xs font-medium text-primary-800">{signature.created_at ? dateTimeLabel(signature.created_at, locale) : '—'}</p>
          </div>
          <div className="rounded-xl bg-primary-50/60 px-3 py-2">
            <p className="text-[10px] uppercase tracking-wide text-primary-400">Link expires</p>
            <p className="mt-0.5 text-xs font-medium text-primary-800">{signature.expires_at ? dateLabel(signature.expires_at, locale) : 'No expiry'}</p>
          </div>
          {signature.signed_at ? (
            <div className="rounded-xl bg-emerald-50 px-3 py-2">
              <p className="text-[10px] uppercase tracking-wide text-emerald-500">Signed</p>
              <p className="mt-0.5 text-xs font-medium text-emerald-800">{dateTimeLabel(signature.signed_at, locale)} by {signature.signed_name || signature.signer_name}</p>
            </div>
          ) : null}
          <div className="rounded-xl bg-primary-50/60 px-3 py-2">
            <p className="text-[10px] uppercase tracking-wide text-primary-400">Content SHA-256</p>
            <p className="mt-0.5 truncate font-mono text-[10px] text-primary-700">{signature.content_hash || '—'}</p>
          </div>
        </div>
      </div>

      {signature.body ? (
        <Section title="Agreement text">
          <div className="whitespace-pre-line rounded-xl border border-primary-100 bg-primary-50/30 p-4 text-xs leading-relaxed text-primary-700">{signature.body}</div>
        </Section>
      ) : null}

      <Section title="How it works">
        <div className="grid gap-3 sm:grid-cols-3">
          {[
            { icon: Link2, title: 'Share the link', text: 'The client opens it in any browser. No account, no app.' },
            { icon: Fingerprint, title: 'Sign & consent', text: 'They draw a signature and confirm consent; name, time, IP and user agent are recorded.' },
            { icon: ShieldCheck, title: 'Keep the proof', text: 'The SHA-256 hash and certificate stay attached to the matter.' },
          ].map((step) => (
            <div key={step.title} className="rounded-xl border border-primary-100 p-3">
              <step.icon className="h-4 w-4 text-primary-500" />
              <p className="mt-1.5 text-xs font-semibold text-primary-900">{step.title}</p>
              <p className="mt-0.5 text-[11px] text-primary-500">{step.text}</p>
            </div>
          ))}
        </div>
      </Section>
    </div>
  )
}
