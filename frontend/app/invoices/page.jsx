'use client'

import { useCallback, useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import {
  ArrowLeft,
  Banknote,
  Check,
  CheckCircle2,
  ChevronRight,
  CreditCard,
  Download,
  ExternalLink,
  FileText,
  Loader2,
  Mail,
  Plus,
  Printer,
  ReceiptText,
  Search,
  Send,
  Smartphone,
  Trash2,
  Wallet,
  X,
} from 'lucide-react'
import { api, getStoredUser, getToken } from '@/lib/api'
import { useI18n } from '@/lib/i18n'
import { localeFor } from '@/lib/locale'
import {
  INVOICE_STATUSES,
  dateLabel,
  dateTimeLabel,
  money,
  titleCase,
} from '@/lib/practice'
import StatusPill from '@/components/practice/StatusPill'
import { Empty, Field, INPUT, Notice, Section, SELECT, Spinner, TEXTAREA } from '@/components/practice/PracticeUI'

const EMPTY_ITEM = { description: '', quantity: 1, unit_price: '' }
const API_BASE = process.env.NEXT_PUBLIC_API_URL || ''

async function openAuthenticatedHtml(path) {
  const token = getToken()
  const res = await fetch(`${API_BASE}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  if (!res.ok) throw new Error('Could not open the printable document')
  const html = await res.text()
  const url = URL.createObjectURL(new Blob([html], { type: 'text/html' }))
  const win = window.open(url, '_blank')
  if (!win) URL.revokeObjectURL(url)
  setTimeout(() => URL.revokeObjectURL(url), 60000)
}

export default function InvoicesPage() {
  const router = useRouter()
  const { lang } = useI18n()
  const locale = localeFor(lang)

  const [user, setUser] = useState(null)
  const [booting, setBooting] = useState(true)
  const [invoices, setInvoices] = useState([])
  const [summary, setSummary] = useState(null)
  const [matters, setMatters] = useState([])
  const [filter, setFilter] = useState('')
  const [query, setQuery] = useState('')
  const [selectedId, setSelectedId] = useState(null)
  const [showCreate, setShowCreate] = useState(false)
  const [form, setForm] = useState({ matter_id: '', client_name: '', client_email: '', client_address: '', currency: 'DZD', tax_rate: '', notes: '', due_at: '', status: 'draft', items: [{ ...EMPTY_ITEM }] })
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [busy, setBusy] = useState('')
  const [payMethod, setPayMethod] = useState('cib')
  const [payReference, setPayReference] = useState('')
  const [checkoutInfo, setCheckoutInfo] = useState(null)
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
    const idParam = params.get('i')
    if (idParam && /^\d+$/.test(idParam)) setSelectedId(Number(idParam))
    if (params.get('new') === '1') {
      setShowCreate(true)
      const matterParam = params.get('matter')
      const clientParam = params.get('client') || ''
      if (matterParam) setForm((prev) => ({ ...prev, matter_id: matterParam }))
      if (clientParam) setForm((prev) => ({ ...prev, client_name: clientParam }))
    }
    setBooting(false)
  }, [router])

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [list, sums, matterData] = await Promise.all([
        api(`/api/invoices${filter ? `?status=${filter}` : ''}`),
        api('/api/invoices/summary'),
        api('/api/matters?limit=300'),
      ])
      setInvoices(list.invoices || [])
      setSummary(sums)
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
    if (!user || !showCreate || !form.matter_id) return
    const matter = matters.find((row) => String(row.id) === String(form.matter_id))
    if (!matter) return
    setForm((prev) => ({
      ...prev,
      client_name: prev.client_name || matter.client_name || '',
      client_email: prev.client_email || matter.client_email || '',
      currency: prev.currency || matter.currency || 'DZD',
    }))
  }, [form.matter_id, matters, showCreate, user])

  const selected = useMemo(
    () => invoices.find((row) => row.id === selectedId) || null,
    [invoices, selectedId],
  )

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase()
    if (!needle) return invoices
    return invoices.filter((row) =>
      [row.number, row.client_name, row.client_email]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(needle)),
    )
  }, [invoices, query])

  const syncUrl = (params) => {
    const next = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== '' && value !== null && value !== undefined) next.set(key, value)
    })
    const suffix = next.toString()
    window.history.replaceState({}, '', `/invoices${suffix ? `?${suffix}` : ''}`)
  }

  const openInvoice = (id) => {
    setSelectedId(id)
    setShowCreate(false)
    setCheckoutInfo(null)
    setPayReference('')
    syncUrl({ i: id })
  }

  const closeDetail = () => {
    setSelectedId(null)
    syncUrl({})
  }

  const openCreate = () => {
    setForm({
      matter_id: '',
      client_name: '',
      client_email: '',
      client_address: '',
      currency: 'DZD',
      tax_rate: '',
      notes: '',
      due_at: '',
      status: 'draft',
      items: [{ ...EMPTY_ITEM }],
    })
    setShowCreate(true)
    setSelectedId(null)
    syncUrl({ new: 1 })
  }

  const setItem = (index, key, value) => {
    setForm((prev) => ({
      ...prev,
      items: prev.items.map((item, i) => (i === index ? { ...item, [key]: value } : item)),
    }))
  }

  const addItem = () => setForm((prev) => ({ ...prev, items: [...prev.items, { ...EMPTY_ITEM }] }))
  const removeItem = (index) => setForm((prev) => ({ ...prev, items: prev.items.filter((_, i) => i !== index) }))

  const totals = useMemo(() => {
    const items = form.items.map((item) => ({
      amount: Math.max(0, Number(item.quantity || 0)) * Math.max(0, Number(item.unit_price || 0)),
    }))
    const subtotal = items.reduce((sum, item) => sum + item.amount, 0)
    const tax = subtotal * (Math.max(0, Number(form.tax_rate || 0)) / 100)
    return { subtotal, tax, total: subtotal + tax }
  }, [form.items, form.tax_rate])

  const createInvoice = async (event) => {
    event.preventDefault()
    const items = form.items
      .filter((item) => item.description.trim())
      .map((item) => ({
        description: item.description.trim(),
        quantity: Number(item.quantity || 0),
        unit_price: Number(item.unit_price || 0),
      }))
    if (items.length === 0) {
      setError('Add at least one line item.')
      return
    }
    setSaving(true)
    setError('')
    try {
      const body = {
        matter_id: form.matter_id ? Number(form.matter_id) : null,
        client_name: form.client_name,
        client_email: form.client_email,
        client_address: form.client_address,
        currency: form.currency || 'DZD',
        tax_rate: form.tax_rate === '' ? null : Number(form.tax_rate),
        notes: form.notes,
        due_at: form.due_at ? `${form.due_at}T17:00:00` : null,
        status: form.status,
        items,
      }
      const data = await api('/api/invoices', { method: 'POST', body })
      setShowCreate(false)
      setNotice(`Invoice ${data.invoice.number} created.`)
      await load()
      openInvoice(data.invoice.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const sendInvoice = async (invoice) => {
    if (!invoice.client_email) {
      setError('Add the client email before sending.')
      return
    }
    setBusy(`send-${invoice.id}`)
    try {
      const data = await api(`/api/invoices/${invoice.id}/send`, { method: 'POST' })
      setNotice(
        data.delivery === 'sent'
          ? `Invoice ${invoice.number} emailed to ${invoice.client_email}.`
          : `Invoice ${invoice.number} queued for delivery. Configure SMTP to send it automatically.`,
      )
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const markPaid = async (invoice) => {
    setBusy(`paid-${invoice.id}`)
    try {
      await api(`/api/invoices/${invoice.id}/mark-paid`, {
        method: 'POST',
        body: { method: payMethod, reference: payReference },
      })
      setNotice(`Invoice ${invoice.number} marked paid.`)
      setPayReference('')
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const startCheckout = async (invoice) => {
    setBusy(`checkout-${invoice.id}`)
    setCheckoutInfo(null)
    try {
      const data = await api(`/api/invoices/${invoice.id}/checkout`, { method: 'POST' })
      if (data.configured && data.checkout_url) {
        window.open(data.checkout_url, '_blank', 'noopener')
      } else {
        setCheckoutInfo(data)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const voidInvoice = async (invoice) => {
    if (!window.confirm(`Void invoice ${invoice.number}? This cannot be undone.`)) return
    try {
      await api(`/api/invoices/${invoice.id}`, { method: 'DELETE' })
      setNotice('Invoice voided.')
      setSelectedId(null)
      await load()
      syncUrl({})
    } catch (err) {
      setError(err.message)
    }
  }

  const printInvoice = async (invoice) => {
    try {
      await openAuthenticatedHtml(`/api/invoices/${invoice.id}/print`)
    } catch (err) {
      setError(err.message)
    }
  }

  if (booting || !user) return <Spinner label="Opening invoices…" />

  return (
    <div className="min-h-screen bg-gradient-hero py-8">
      <div className="container mx-auto max-w-6xl px-4">
        <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="font-serif text-2xl font-bold text-primary-900">{selectedId ? 'Invoice' : 'Invoices'}</h1>
            <p className="mt-0.5 text-sm text-primary-500">
              {selectedId ? 'Send it, collect payment, print it.' : 'Bill clients, track what is outstanding and get paid online or by bank.'}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {selectedId ? (
              <button type="button" onClick={closeDetail} className="btn-secondary inline-flex items-center gap-2 py-2 text-sm">
                <ArrowLeft className="h-4 w-4" /> All invoices
              </button>
            ) : null}
            <button type="button" onClick={openCreate} className="btn-primary inline-flex items-center gap-2 py-2 text-sm">
              <Plus className="h-4 w-4" /> New invoice
            </button>
          </div>
        </div>

        <Notice tone="error" onClose={() => setError('')}>{error}</Notice>
        <Notice tone="success" onClose={() => setNotice('')}>{notice}</Notice>

        <div className="mb-5 grid gap-3 sm:grid-cols-3">
          {[
            { label: 'Outstanding', value: money(summary?.outstanding || 0), tone: 'amber', icon: ReceiptText },
            { label: 'Paid', value: money(summary?.paid || 0), tone: 'emerald', icon: CheckCircle2 },
            { label: 'Drafts', value: summary?.by_status?.draft?.count || 0, tone: 'slate', icon: FileText },
          ].map((stat) => (
            <div key={stat.label} className="rounded-2xl border border-primary-100 bg-white p-4">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-[10px] uppercase tracking-wide text-primary-400">{stat.label}</p>
                  <p className="mt-1 text-xl font-bold text-primary-900">{stat.value}</p>
                </div>
                <span className={`flex h-9 w-9 items-center justify-center rounded-xl ${
                  stat.tone === 'amber' ? 'bg-amber-50 text-amber-600'
                    : stat.tone === 'emerald' ? 'bg-emerald-50 text-emerald-600'
                      : 'bg-primary-50 text-primary-500'
                }`}>
                  <stat.icon className="h-4 w-4" />
                </span>
              </div>
            </div>
          ))}
        </div>

        {showCreate ? (
          <Section
            title="New invoice"
            subtitle="Line items, tax and a due date. Link it to a matter to share it through the client portal."
            className="mb-5"
            action={<button type="button" onClick={() => { setShowCreate(false); syncUrl({}) }} className="rounded-lg p-1.5 text-primary-400 hover:bg-primary-50 hover:text-primary-700"><X className="h-4 w-4" /></button>}
          >
            <form onSubmit={createInvoice} className="space-y-4">
              <div className="grid gap-3 sm:grid-cols-3">
                <Field label="Matter (optional)">
                  <select value={form.matter_id} onChange={(e) => setForm({ ...form, matter_id: e.target.value })} className={SELECT}>
                    <option value="">No matter — standalone invoice</option>
                    {matters.map((matter) => <option key={matter.id} value={matter.id}>{matter.reference} · {matter.title}</option>)}
                  </select>
                </Field>
                <Field label="Client name">
                  <input value={form.client_name} onChange={(e) => setForm({ ...form, client_name: e.target.value })} className={INPUT} placeholder="Client or company" />
                </Field>
                <Field label="Client email">
                  <input type="email" value={form.client_email} onChange={(e) => setForm({ ...form, client_email: e.target.value })} className={INPUT} placeholder="client@example.com" />
                </Field>
                <Field label="Client address" className="sm:col-span-2">
                  <input value={form.client_address} onChange={(e) => setForm({ ...form, client_address: e.target.value })} className={INPUT} placeholder="Street, city, Algeria" />
                </Field>
                <Field label="Due date">
                  <input type="date" value={form.due_at} onChange={(e) => setForm({ ...form, due_at: e.target.value })} className={INPUT} />
                </Field>
              </div>

              <div className="overflow-x-auto rounded-xl border border-primary-100">
                <table className="w-full min-w-[560px] text-left text-xs">
                  <thead className="bg-primary-50/60 text-[10px] uppercase tracking-wide text-primary-400">
                    <tr>
                      <th className="px-3 py-2 font-semibold">Description</th>
                      <th className="w-24 px-2 py-2 font-semibold">Qty</th>
                      <th className="w-32 px-2 py-2 font-semibold">Unit price</th>
                      <th className="w-28 px-2 py-2 text-right font-semibold">Amount</th>
                      <th className="w-10 px-2 py-2" />
                    </tr>
                  </thead>
                  <tbody>
                    {form.items.map((item, index) => (
                      <tr key={index} className="border-t border-primary-50">
                        <td className="px-3 py-2">
                          <input value={item.description} onChange={(e) => setItem(index, 'description', e.target.value)} className={`${INPUT} py-1.5 text-xs`} placeholder="Consultation, filing, retainer…" />
                        </td>
                        <td className="px-2 py-2">
                          <input type="number" min="0" step="0.01" value={item.quantity} onChange={(e) => setItem(index, 'quantity', e.target.value)} className={`${INPUT} py-1.5 text-xs`} />
                        </td>
                        <td className="px-2 py-2">
                          <input type="number" min="0" step="0.01" value={item.unit_price} onChange={(e) => setItem(index, 'unit_price', e.target.value)} className={`${INPUT} py-1.5 text-xs`} placeholder="0" />
                        </td>
                        <td className="px-2 py-2 text-right text-xs font-semibold text-primary-800">
                          {money(Number(item.quantity || 0) * Number(item.unit_price || 0), form.currency)}
                        </td>
                        <td className="px-2 py-2">
                          <button type="button" onClick={() => removeItem(index)} disabled={form.items.length === 1} className="rounded p-1 text-red-400 hover:bg-red-50 hover:text-red-600 disabled:opacity-30" aria-label="Remove item">
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <button type="button" onClick={addItem} className="inline-flex items-center gap-1 text-[11px] font-semibold text-primary-600 hover:underline">
                <Plus className="h-3.5 w-3.5" /> Add line item
              </button>

              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <Field label="Tax rate (%)">
                      <input type="number" min="0" max="100" step="0.01" value={form.tax_rate} onChange={(e) => setForm({ ...form, tax_rate: e.target.value })} className={INPUT} placeholder="19" />
                    </Field>
                    <Field label="Currency">
                      <input value={form.currency} onChange={(e) => setForm({ ...form, currency: e.target.value.toUpperCase() })} className={INPUT} maxLength={8} />
                    </Field>
                  </div>
                  <Field label="Notes">
                    <textarea value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} className={`${TEXTAREA} min-h-[76px]`} placeholder="Payment terms, bank details, thank-you note…" />
                  </Field>
                </div>
                <div className="rounded-xl border border-primary-100 bg-primary-50/40 p-4 text-xs">
                  <div className="flex justify-between py-1 text-primary-600"><span>Subtotal</span><span>{money(totals.subtotal, form.currency)}</span></div>
                  <div className="flex justify-between py-1 text-primary-600"><span>Tax ({form.tax_rate || 0}%)</span><span>{money(totals.tax, form.currency)}</span></div>
                  <div className="mt-2 flex justify-between border-t border-primary-200 pt-2 text-base font-bold text-primary-900"><span>Total</span><span>{money(totals.total, form.currency)}</span></div>
                  <div className="mt-4 flex justify-end">
                    <button type="submit" disabled={saving} className="btn-primary inline-flex items-center gap-2 py-2 text-sm disabled:opacity-50">
                      {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />}
                      Create invoice
                    </button>
                  </div>
                </div>
              </div>
            </form>
          </Section>
        ) : null}

        {selected ? (
          <InvoiceDetail
            invoice={selected}
            locale={locale}
            busy={busy}
            payMethod={payMethod}
            setPayMethod={setPayMethod}
            payReference={payReference}
            setPayReference={setPayReference}
            checkoutInfo={checkoutInfo}
            onSend={() => sendInvoice(selected)}
            onMarkPaid={() => markPaid(selected)}
            onCheckout={() => startCheckout(selected)}
            onPrint={() => printInvoice(selected)}
            onVoid={() => voidInvoice(selected)}
          />
        ) : (
          <Section
            title="All invoices"
            action={
              <div className="flex flex-wrap items-center gap-1.5">
                <div className="relative">
                  <Search className="pointer-events-none absolute start-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-primary-300" />
                  <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search invoices…" className={`${INPUT} w-48 py-1.5 ps-8 text-xs`} />
                </div>
                <select value={filter} onChange={(e) => setFilter(e.target.value)} className={`${INPUT} w-auto py-1.5 text-xs`}>
                  <option value="">All statuses</option>
                  {INVOICE_STATUSES.map((status) => <option key={status} value={status}>{titleCase(status)}</option>)}
                </select>
              </div>
            }
          >
            {loading ? (
              <Spinner label="Loading invoices…" />
            ) : visible.length === 0 ? (
              <Empty
                icon={ReceiptText}
                title="No invoices yet"
                text="Create your first invoice with line items and a due date."
                action={<button type="button" onClick={openCreate} className="btn-primary inline-flex items-center gap-1.5 py-2 text-xs"><Plus className="h-3.5 w-3.5" /> New invoice</button>}
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[680px] text-left text-xs">
                  <thead>
                    <tr className="border-b border-primary-100 text-[10px] uppercase tracking-wide text-primary-400">
                      <th className="py-2 pe-3 font-semibold">Invoice</th>
                      <th className="py-2 pe-3 font-semibold">Client</th>
                      <th className="py-2 pe-3 font-semibold">Issued</th>
                      <th className="py-2 pe-3 font-semibold">Due</th>
                      <th className="py-2 pe-3 text-right font-semibold">Total</th>
                      <th className="py-2 pe-3 font-semibold">Status</th>
                      <th className="py-2 font-semibold" />
                    </tr>
                  </thead>
                  <tbody>
                    {visible.map((invoice) => (
                      <tr key={invoice.id} className="border-b border-primary-50 last:border-0 hover:bg-primary-50/40">
                        <td className="py-2.5 pe-3">
                          <button type="button" onClick={() => openInvoice(invoice.id)} className="font-semibold text-primary-900 hover:underline">{invoice.number}</button>
                          {invoice.matter_id ? <span className="block text-[10px] text-primary-400">linked to matter #{invoice.matter_id}</span> : null}
                        </td>
                        <td className="py-2.5 pe-3 text-primary-600">{invoice.client_name || '—'}</td>
                        <td className="py-2.5 pe-3 text-primary-600">{invoice.issued_at ? dateLabel(invoice.issued_at, locale) : '—'}</td>
                        <td className="py-2.5 pe-3 text-primary-600">{invoice.due_at ? dateLabel(invoice.due_at, locale) : '—'}</td>
                        <td className="py-2.5 pe-3 text-right font-semibold text-primary-900">{money(invoice.total, invoice.currency)}</td>
                        <td className="py-2.5 pe-3"><StatusPill status={invoice.status} /></td>
                        <td className="py-2.5 text-right">
                          <button type="button" onClick={() => openInvoice(invoice.id)} className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-primary-500 hover:text-primary-800">
                            Open <ChevronRight className="h-3 w-3" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Section>
        )}
      </div>
    </div>
  )
}

function InvoiceDetail({
  invoice,
  locale,
  busy,
  payMethod,
  setPayMethod,
  payReference,
  setPayReference,
  checkoutInfo,
  onSend,
  onMarkPaid,
  onCheckout,
  onPrint,
  onVoid,
}) {
  const paid = invoice.status === 'paid'
  return (
    <div className="space-y-4">
      <div className="rounded-2xl border border-primary-100 bg-white p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <StatusPill status={invoice.status} />
              {invoice.matter_id ? (
                <Link href={`/matters?m=${invoice.matter_id}`} className="rounded-full border border-primary-100 bg-primary-50 px-2 py-0.5 text-[10px] font-semibold text-primary-600 hover:bg-primary-100">
                  Matter #{invoice.matter_id}
                </Link>
              ) : null}
            </div>
            <h2 className="mt-2 font-serif text-2xl font-bold text-primary-900">{invoice.number}</h2>
            <p className="mt-1 text-xs text-primary-500">
              {invoice.client_name || 'No client'}
              {invoice.client_email ? ` · ${invoice.client_email}` : ''}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={onPrint} className="btn-secondary inline-flex items-center gap-1.5 py-2 text-xs">
              <Printer className="h-3.5 w-3.5" /> Print
            </button>
            {!paid ? (
              <>
                <button type="button" onClick={onSend} disabled={busy === `send-${invoice.id}`} className="btn-secondary inline-flex items-center gap-1.5 py-2 text-xs disabled:opacity-50">
                  {busy === `send-${invoice.id}` ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Send className="h-3.5 w-3.5" />}
                  Send
                </button>
                <button type="button" onClick={onVoid} className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-white px-3 py-2 text-xs font-medium text-red-600 hover:bg-red-50">
                  Void
                </button>
              </>
            ) : (
              <span className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-700">
                <CheckCircle2 className="h-3.5 w-3.5" /> Paid {invoice.paid_at ? dateLabel(invoice.paid_at, locale) : ''}
              </span>
            )}
          </div>
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-3">
          <div className="rounded-xl bg-primary-50/60 px-3 py-2">
            <p className="text-[10px] uppercase tracking-wide text-primary-400">Issued</p>
            <p className="mt-0.5 text-xs font-medium text-primary-800">{invoice.issued_at ? dateLabel(invoice.issued_at, locale) : '—'}</p>
          </div>
          <div className="rounded-xl bg-primary-50/60 px-3 py-2">
            <p className="text-[10px] uppercase tracking-wide text-primary-400">Due</p>
            <p className="mt-0.5 text-xs font-medium text-primary-800">{invoice.due_at ? dateLabel(invoice.due_at, locale) : 'On receipt'}</p>
          </div>
          <div className="rounded-xl bg-primary-900 px-3 py-2 text-white">
            <p className="text-[10px] uppercase tracking-wide text-primary-300">Total</p>
            <p className="mt-0.5 text-base font-bold text-accent-300">{money(invoice.total, invoice.currency)}</p>
          </div>
        </div>
      </div>

      <div className="rounded-2xl border border-primary-100 bg-white p-5">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[520px] text-left text-xs">
            <thead>
              <tr className="border-b-2 border-primary-800 text-[10px] uppercase tracking-wide text-primary-500">
                <th className="py-2 pe-3 font-semibold">Description</th>
                <th className="py-2 pe-3 text-right font-semibold">Qty</th>
                <th className="py-2 pe-3 text-right font-semibold">Unit</th>
                <th className="py-2 text-right font-semibold">Amount</th>
              </tr>
            </thead>
            <tbody>
              {(invoice.items || []).map((item, index) => (
                <tr key={index} className="border-b border-primary-50">
                  <td className="py-2 pe-3 text-primary-800">{item.description}</td>
                  <td className="py-2 pe-3 text-right text-primary-600">{item.quantity}</td>
                  <td className="py-2 pe-3 text-right text-primary-600">{money(item.unit_price, invoice.currency)}</td>
                  <td className="py-2 text-right font-semibold text-primary-900">{money(item.amount, invoice.currency)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="ms-auto mt-4 max-w-xs space-y-1 text-xs">
          <div className="flex justify-between text-primary-600"><span>Subtotal</span><span>{money(invoice.subtotal, invoice.currency)}</span></div>
          <div className="flex justify-between text-primary-600"><span>Tax ({invoice.tax_rate}%)</span><span>{money((invoice.subtotal || 0) * ((invoice.tax_rate || 0) / 100), invoice.currency)}</span></div>
          <div className="flex justify-between border-t border-primary-200 pt-1 text-sm font-bold text-primary-900"><span>Total</span><span>{money(invoice.total, invoice.currency)}</span></div>
        </div>
        {invoice.notes ? <p className="mt-4 whitespace-pre-line border-t border-primary-100 pt-3 text-[11px] text-primary-500">{invoice.notes}</p> : null}
        {invoice.payment_method ? (
          <p className="mt-2 text-[11px] text-primary-400">
            Paid by {titleCase(invoice.payment_method)}{invoice.payment_reference ? ` · ref ${invoice.payment_reference}` : ''}
          </p>
        ) : null}
      </div>

      {!paid ? (
        <div className="grid gap-4 sm:grid-cols-2">
          <Section title="Record a payment" subtitle="Bank transfer, CIB, Edahabia, PayPal or cash. Manual settlement stays first-class.">
            <div className="space-y-2">
              <Field label="Method">
                <select value={payMethod} onChange={(e) => setPayMethod(e.target.value)} className={SELECT}>
                  <option value="cib">CIB card</option>
                  <option value="edahabia">Edahabia</option>
                  <option value="bank">Bank transfer</option>
                  <option value="paypal">PayPal</option>
                  <option value="cash">Cash</option>
                  <option value="manual">Other</option>
                </select>
              </Field>
              <Field label="Reference">
                <input value={payReference} onChange={(e) => setPayReference(e.target.value)} className={INPUT} placeholder="Transaction or receipt number" />
              </Field>
              <button type="button" onClick={onMarkPaid} disabled={busy === `paid-${invoice.id}`} className="btn-primary inline-flex w-full items-center justify-center gap-2 py-2 text-xs disabled:opacity-50">
                {busy === `paid-${invoice.id}` ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Banknote className="h-3.5 w-3.5" />}
                Mark as paid
              </button>
            </div>
          </Section>

          <Section title="Online checkout" subtitle="When Chargily is configured, the client can pay by card. Otherwise use the manual flow.">
            <button type="button" onClick={onCheckout} disabled={busy === `checkout-${invoice.id}`} className="btn-secondary inline-flex w-full items-center justify-center gap-2 py-2 text-xs disabled:opacity-50">
              {busy === `checkout-${invoice.id}` ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <CreditCard className="h-3.5 w-3.5" />}
              Create checkout link
            </button>
            {checkoutInfo ? (
              <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-[11px] text-amber-900">
                <p className="font-semibold">{checkoutInfo.configured ? 'Checkout ready' : 'Online checkout is not configured'}</p>
                <p className="mt-1">{checkoutInfo.message}</p>
                {checkoutInfo.manual ? (
                  <div className="mt-2 space-y-0.5">
                    {checkoutInfo.manual.cib_account ? <p>CIB: {checkoutInfo.manual.cib_account}</p> : null}
                    {checkoutInfo.manual.edahabia_account ? <p>Edahabia: {checkoutInfo.manual.edahabia_account}</p> : null}
                    {checkoutInfo.manual.support_email ? <p>Support: {checkoutInfo.manual.support_email}</p> : null}
                  </div>
                ) : null}
              </div>
            ) : null}
            <p className="mt-2 text-[10px] text-primary-400">
              Chargily accepts CIB and Edahabia cards. The webhook marks the invoice paid automatically when the payment succeeds.
            </p>
          </Section>
        </div>
      ) : null}
    </div>
  )
}
