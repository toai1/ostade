'use client'

import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import {
  AlertTriangle,
  ArrowLeft,
  Briefcase,
  CalendarClock,
  CalendarDays,
  Check,
  ChevronRight,
  ClipboardList,
  Download,
  FileSignature,
  FileText,
  FolderOpen,
  Globe,
  Link2,
  Loader2,
  Mail,
  MapPin,
  Paperclip,
  Pencil,
  Phone,
  Plus,
  ReceiptText,
  Search,
  Send,
  Trash2,
  Upload,
  User,
  X,
} from 'lucide-react'
import { api, downloadFile, getStoredUser, getToken } from '@/lib/api'
import { useI18n } from '@/lib/i18n'
import { localeFor } from '@/lib/locale'
import {
  DOCUMENT_KINDS,
  EVENT_TYPES,
  MATTER_CATEGORIES,
  MATTER_STATUSES,
  PRIORITIES,
  categoryLabel,
  copyText,
  dateLabel,
  dateTimeLabel,
  fileSize,
  isoLocalInput,
  money,
  publicBase,
  readParam,
  titleCase,
} from '@/lib/practice'
import StatusPill from '@/components/practice/StatusPill'
import { CopyButton, Empty, Field, INPUT, LABEL, Notice, SELECT, Section, Spinner, Tabs, TEXTAREA } from '@/components/practice/PracticeUI'

const EMPTY_MATTER = {
  title: '',
  category: 'commercial',
  status: 'active',
  priority: 'normal',
  client_name: '',
  client_email: '',
  client_phone: '',
  client_company: '',
  opposing_party: '',
  opposing_counsel: '',
  court: '',
  case_number: '',
  description: '',
  fee_type: 'fixed',
  fee_amount: '',
  currency: 'DZD',
}

const EMPTY_EVENT = {
  title: '',
  starts_at: '',
  event_type: 'hearing',
  duration_minutes: 60,
  court: '',
  room: '',
  notes: '',
}

function matterFromDetail(row) {
  return {
    title: row.title || '',
    category: row.category || 'other',
    status: row.status || 'active',
    priority: row.priority || 'normal',
    client_name: row.client_name || '',
    client_email: row.client_email || '',
    client_phone: row.client_phone || '',
    client_company: row.client_company || '',
    opposing_party: row.opposing_party || '',
    opposing_counsel: row.opposing_counsel || '',
    court: row.court || '',
    case_number: row.case_number || '',
    description: row.description || '',
    fee_type: row.fee_type || 'fixed',
    fee_amount: row.fee_amount || '',
    currency: row.currency || 'DZD',
  }
}

export default function MattersPage() {
  const router = useRouter()
  const { lang } = useI18n()
  const locale = localeFor(lang)

  const [user, setUser] = useState(null)
  const [booting, setBooting] = useState(true)
  const [matters, setMatters] = useState([])
  const [presets, setPresets] = useState([])
  const [filters, setFilters] = useState({ status: '', q: '' })
  const [query, setQuery] = useState('')
  const [selectedId, setSelectedId] = useState(null)
  const [detail, setDetail] = useState(null)
  const [related, setRelated] = useState({ documents: [], events: [], invoices: [], signatures: [] })
  const [tab, setTab] = useState('overview')
  const [loadingList, setLoadingList] = useState(false)
  const [loadingDetail, setLoadingDetail] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [showCreate, setShowCreate] = useState(false)
  const [form, setForm] = useState(EMPTY_MATTER)
  const [editing, setEditing] = useState(false)
  const [saving, setSaving] = useState(false)
  const [noteText, setNoteText] = useState('')
  const [docKind, setDocKind] = useState('other')
  const [docNote, setDocNote] = useState('')
  const [docVisible, setDocVisible] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [eventForm, setEventForm] = useState(EMPTY_EVENT)
  const [deadlinePreset, setDeadlinePreset] = useState('')
  const [deadlineFrom, setDeadlineFrom] = useState('')
  const [deadlineDays, setDeadlineDays] = useState('')
  const [deadlineBusiness, setDeadlineBusiness] = useState(false)
  const [deadlineResult, setDeadlineResult] = useState(null)
  const fileRef = useRef(null)

  const selectedMatter = detail?.matter || null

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
    const matterParam = params.get('m')
    if (matterParam && /^\d+$/.test(matterParam)) setSelectedId(Number(matterParam))
    if (params.get('new') === '1') setShowCreate(true)
    const statusParam = params.get('status') || ''
    const queryParam = params.get('q') || ''
    if (statusParam) setFilters((prev) => ({ ...prev, status: statusParam }))
    if (queryParam) {
      setFilters((prev) => ({ ...prev, q: queryParam }))
      setQuery(queryParam)
    }
    setBooting(false)
  }, [router])

  const loadList = useCallback(async () => {
    if (!getToken()) return
    setLoadingList(true)
    try {
      const params = new URLSearchParams()
      if (filters.status) params.set('status', filters.status)
      if (filters.q) params.set('q', filters.q)
      const data = await api(`/api/matters${params.toString() ? `?${params}` : ''}`)
      setMatters(data.matters || [])
      setError('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoadingList(false)
    }
  }, [filters])

  useEffect(() => {
    if (!user) return
    loadList()
    api('/api/matters/meta')
      .then((data) => setPresets(data.deadline_presets || []))
      .catch(() => setPresets([]))
  }, [user, loadList])

  const loadDetail = useCallback(async (id) => {
    setLoadingDetail(true)
    try {
      const [data, docs, events, invoices, signatures] = await Promise.all([
        api(`/api/matters/${id}`),
        api(`/api/matters/${id}/documents`),
        api(`/api/matters/${id}/events`),
        api(`/api/matters/${id}/invoices`),
        api(`/api/matters/${id}/signatures`),
      ])
      setDetail(data)
      setRelated({
        documents: docs.documents || [],
        events: events.events || [],
        invoices: invoices.invoices || [],
        signatures: signatures.signatures || [],
      })
      setDeadlineResult(null)
      setError('')
    } catch (err) {
      setDetail(null)
      setError(err.message)
    } finally {
      setLoadingDetail(false)
    }
  }, [])

  useEffect(() => {
    if (user && selectedId) loadDetail(selectedId)
  }, [user, selectedId, loadDetail])

  const syncUrl = (params) => {
    const next = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== '' && value !== null && value !== undefined) next.set(key, value)
    })
    const suffix = next.toString()
    window.history.replaceState({}, '', `/matters${suffix ? `?${suffix}` : ''}`)
  }

  const openMatter = (id) => {
    setSelectedId(id)
    setTab('overview')
    setEditing(false)
    setShowCreate(false)
    syncUrl({ m: id })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const closeDetail = () => {
    setSelectedId(null)
    setDetail(null)
    setEditing(false)
    syncUrl({})
  }

  const openCreate = () => {
    setForm(EMPTY_MATTER)
    setShowCreate(true)
    setEditing(false)
    syncUrl({ new: 1 })
  }

  const closeCreate = () => {
    setShowCreate(false)
    setForm(EMPTY_MATTER)
    if (selectedId) syncUrl({ m: selectedId })
    else syncUrl({})
  }

  const runSearch = (event) => {
    event?.preventDefault()
    setFilters((prev) => ({ ...prev, q: query.trim() }))
  }

  const createMatter = async (event) => {
    event.preventDefault()
    if (!form.title.trim()) {
      setError('Give the matter a title first.')
      return
    }
    setSaving(true)
    setError('')
    try {
      const payload = {
        ...form,
        fee_amount: Number(form.fee_amount || 0),
      }
      const data = await api('/api/matters', { method: 'POST', body: payload })
      const id = data.matter.id
      setShowCreate(false)
      setForm(EMPTY_MATTER)
      setNotice(`Matter ${data.matter.reference} created.`)
      await loadList()
      openMatter(id)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const startEdit = () => {
    if (!selectedMatter) return
    setForm(matterFromDetail(selectedMatter))
    setEditing(true)
    setTab('overview')
  }

  const saveEdit = async (event) => {
    event.preventDefault()
    if (!selectedMatter) return
    setSaving(true)
    setError('')
    try {
      await api(`/api/matters/${selectedMatter.id}`, {
        method: 'PUT',
        body: { ...form, fee_amount: Number(form.fee_amount || 0) },
      })
      setEditing(false)
      setNotice('Matter updated.')
      await Promise.all([loadList(), loadDetail(selectedMatter.id)])
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const archiveMatter = async () => {
    if (!selectedMatter) return
    if (!window.confirm('Archive this matter? It stays searchable but leaves the active list.')) return
    try {
      await api(`/api/matters/${selectedMatter.id}`, { method: 'DELETE' })
      setNotice('Matter archived.')
      closeDetail()
      await loadList()
    } catch (err) {
      setError(err.message)
    }
  }

  const togglePortal = async () => {
    if (!selectedMatter) return
    try {
      const next = !selectedMatter.portal_enabled
      const data = await api(`/api/matters/${selectedMatter.id}/portal?enabled=${next}`, { method: 'POST' })
      setNotice(next ? 'Client portal enabled. Share the private link with your client.' : 'Client portal disabled.')
      await loadDetail(selectedMatter.id)
      if (data.link) {
        await copyText(data.link)
      }
    } catch (err) {
      setError(err.message)
    }
  }

  const addNote = async (event) => {
    event.preventDefault()
    if (!selectedMatter || !noteText.trim()) return
    try {
      await api(`/api/matters/${selectedMatter.id}/notes`, {
        method: 'POST',
        body: { title: 'Note', body: noteText.trim(), kind: 'note' },
      })
      setNoteText('')
      setNotice('Note added to the file.')
      await loadDetail(selectedMatter.id)
    } catch (err) {
      setError(err.message)
    }
  }

  const uploadDocument = async (event) => {
    event.preventDefault()
    const file = fileRef.current?.files?.[0]
    if (!selectedMatter || !file) {
      setError('Choose a file to upload.')
      return
    }
    setUploading(true)
    setError('')
    try {
      const data = new FormData()
      data.append('file', file)
      data.append('kind', docKind)
      if (docNote.trim()) data.append('note', docNote.trim())
      data.append('visible_to_client', docVisible ? 'true' : 'false')
      await api(`/api/matters/${selectedMatter.id}/documents`, { method: 'POST', formData: data })
      if (fileRef.current) fileRef.current.value = ''
      setDocNote('')
      setNotice('Document uploaded.')
      await loadDetail(selectedMatter.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
    }
  }

  const removeDocument = async (doc) => {
    if (!selectedMatter || !window.confirm(`Delete “${doc.filename}”?`)) return
    try {
      await api(`/api/matters/${selectedMatter.id}/documents/${doc.id}`, { method: 'DELETE' })
      setNotice('Document deleted.')
      await loadDetail(selectedMatter.id)
    } catch (err) {
      setError(err.message)
    }
  }

  const addEvent = async (event) => {
    event.preventDefault()
    if (!selectedMatter || !eventForm.title.trim() || !eventForm.starts_at) {
      setError('An event needs a title and a date.')
      return
    }
    try {
      await api(`/api/matters/${selectedMatter.id}/events`, {
        method: 'POST',
        body: {
          ...eventForm,
          duration_minutes: Number(eventForm.duration_minutes || 60),
        },
      })
      setEventForm(EMPTY_EVENT)
      setNotice('Hearing added to the docket.')
      await loadDetail(selectedMatter.id)
    } catch (err) {
      setError(err.message)
    }
  }

  const computeDeadline = async (event) => {
    event.preventDefault()
    if (!selectedMatter) return
    if (!deadlinePreset && !deadlineDays) {
      setError('Pick a procedural deadline or enter a number of days.')
      return
    }
    try {
      const data = await api(`/api/matters/${selectedMatter.id}/deadlines`, {
        method: 'POST',
        body: {
          preset_id: deadlinePreset || null,
          days: deadlineDays ? Number(deadlineDays) : null,
          from_date: deadlineFrom || null,
          business_days: deadlineBusiness,
        },
      })
      setDeadlineResult(data.deadline)
      setNotice('Deadline calculated and added to the docket.')
      await loadDetail(selectedMatter.id)
    } catch (err) {
      setError(err.message)
    }
  }

  const counts = useMemo(() => {
    return {
      documents: related.documents.length,
      events: related.events.length,
      invoices: related.invoices.length,
      signatures: related.signatures.length,
    }
  }, [related])

  if (booting) return <Spinner label="Opening the practice…" />

  return (
    <div className="min-h-screen bg-gradient-hero py-8">
      <div className="container mx-auto max-w-6xl px-4">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-serif text-2xl font-bold text-primary-900">
              {selectedId ? (selectedMatter ? selectedMatter.title : 'Matter') : 'Matters'}
            </h1>
            <p className="mt-0.5 text-sm text-primary-500">
              {selectedId
                ? 'Everything that belongs to this file, in one place.'
                : 'Every client file, hearing, document, invoice and signature.'}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {selectedId ? (
              <>
                <button type="button" onClick={closeDetail} className="btn-secondary inline-flex items-center gap-2 py-2 text-sm">
                  <ArrowLeft className="h-4 w-4" /> All matters
                </button>
                <button type="button" onClick={startEdit} className="btn-secondary inline-flex items-center gap-2 py-2 text-sm">
                  <Pencil className="h-4 w-4" /> Edit
                </button>
              </>
            ) : null}
            <button type="button" onClick={openCreate} className="btn-primary inline-flex items-center gap-2 py-2 text-sm">
              <Plus className="h-4 w-4" /> New matter
            </button>
          </div>
        </div>

        <Notice tone="error" onClose={() => setError('')}>{error}</Notice>
        <Notice tone="success" onClose={() => setNotice('')}>{notice}</Notice>

        {showCreate ? (
          <Section
            title="Open a new matter"
            subtitle="A reference number is generated automatically."
            className="mb-5"
            action={
              <button type="button" onClick={closeCreate} className="rounded-lg p-1.5 text-primary-400 hover:bg-primary-50 hover:text-primary-700">
                <X className="h-4 w-4" />
              </button>
            }
          >
            <MatterForm form={form} setForm={setForm} onSubmit={createMatter} saving={saving} submitLabel="Open matter" onCancel={closeCreate} />
          </Section>
        ) : null}

        <div className={`grid gap-5 ${selectedId ? 'lg:grid-cols-[300px_1fr]' : ''}`}>
          <div className={selectedId ? 'lg:sticky lg:top-24 lg:self-start' : ''}>
            <div className="rounded-2xl border border-primary-100 bg-white p-3">
              <form onSubmit={runSearch} className="mb-2 flex gap-1.5">
                <div className="relative flex-1">
                  <Search className="pointer-events-none absolute start-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-primary-300" />
                  <input
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Search matters…"
                    className={`${INPUT} py-1.5 ps-8 text-xs`}
                  />
                </div>
                <button type="submit" className="rounded-lg bg-primary-800 px-2.5 text-white hover:bg-primary-900" aria-label="Search">
                  <Search className="h-3.5 w-3.5" />
                </button>
              </form>
              <div className="mb-2 flex flex-wrap gap-1">
                <button
                  type="button"
                  onClick={() => setFilters({ status: '', q: filters.q })}
                  className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${!filters.status ? 'bg-primary-800 text-white' : 'bg-primary-50 text-primary-600 hover:bg-primary-100'}`}
                >
                  All
                </button>
                {MATTER_STATUSES.map((status) => (
                  <button
                    key={status.id}
                    type="button"
                    onClick={() => setFilters((prev) => ({ ...prev, status: status.id }))}
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${filters.status === status.id ? 'bg-primary-800 text-white' : 'bg-primary-50 text-primary-600 hover:bg-primary-100'}`}
                  >
                    {status.label}
                  </button>
                ))}
              </div>

              {loadingList ? (
                <div className="flex items-center justify-center py-8 text-primary-400">
                  <Loader2 className="h-4 w-4 animate-spin" />
                </div>
              ) : matters.length === 0 ? (
                <div className="px-2 py-8 text-center">
                  <Briefcase className="mx-auto h-7 w-7 text-primary-200" />
                  <p className="mt-2 text-xs font-semibold text-primary-700">No matters found</p>
                  <p className="mt-1 text-[11px] text-primary-400">
                    {filters.q || filters.status ? 'Try removing a filter.' : 'Open your first matter to get started.'}
                  </p>
                  <button type="button" onClick={openCreate} className="mt-3 text-[11px] font-semibold text-primary-600 hover:underline">
                    + New matter
                  </button>
                </div>
              ) : (
                <div className={`space-y-1 overflow-y-auto pe-0.5 ${selectedId ? 'max-h-[calc(100vh-330px)]' : 'max-h-[70vh]'}`}>
                  {matters.map((matter) => (
                    <button
                      key={matter.id}
                      type="button"
                      onClick={() => openMatter(matter.id)}
                      className={`w-full rounded-xl border px-3 py-2.5 text-left transition-colors ${
                        selectedId === matter.id
                          ? 'border-primary-300 bg-primary-50'
                          : 'border-transparent hover:border-primary-100 hover:bg-primary-50/50'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <p className="line-clamp-2 text-xs font-semibold text-primary-900">{matter.title}</p>
                        <StatusPill status={matter.status} />
                      </div>
                      <p className="mt-1 truncate text-[10px] text-primary-400">
                        {matter.reference} · {categoryLabel(matter.category)}
                      </p>
                      <p className="mt-0.5 truncate text-[11px] text-primary-500">
                        {matter.client_name || 'No client yet'}
                        {matter.court ? ` · ${matter.court}` : ''}
                      </p>
                      <div className="mt-1.5 flex flex-wrap items-center gap-2 text-[10px] text-primary-400">
                        <span className="inline-flex items-center gap-0.5">
                          <Paperclip className="h-3 w-3" /> {matter.document_count || 0}
                        </span>
                        <span className="inline-flex items-center gap-0.5">
                          <CalendarClock className="h-3 w-3" /> {matter.upcoming_count || 0}
                        </span>
                        {matter.updated_at ? <span>updated {dateLabel(matter.updated_at, locale, false)}</span> : null}
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>

          {selectedId ? (
            <div className="min-w-0">
              {loadingDetail && !detail ? (
                <Section><Spinner label="Loading matter…" /></Section>
              ) : !selectedMatter ? (
                <Section>
                  <Empty
                    icon={Briefcase}
                    title="This matter could not be opened"
                    text="It may have been archived or it belongs to another practice."
                    action={<button type="button" onClick={closeDetail} className="btn-secondary py-2 text-sm">Back to matters</button>}
                  />
                </Section>
              ) : (
                <div className="space-y-4">
                  <div className="rounded-2xl border border-primary-100 bg-white p-5">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <StatusPill status={selectedMatter.status} />
                          <StatusPill status={selectedMatter.priority} />
                          <span className="rounded-full border border-primary-100 bg-primary-50 px-2 py-0.5 text-[10px] font-semibold text-primary-600">
                            {selectedMatter.reference}
                          </span>
                          <span className="text-[10px] font-semibold uppercase tracking-wide text-primary-400">{categoryLabel(selectedMatter.category)}</span>
                        </div>
                        <h2 className="mt-2 font-serif text-xl font-bold text-primary-900">{selectedMatter.title}</h2>
                        <p className="mt-1 text-xs text-primary-500">
                          {selectedMatter.client_name || 'No client'}
                          {selectedMatter.client_company ? ` · ${selectedMatter.client_company}` : ''}
                          {selectedMatter.court ? ` · ${selectedMatter.court}` : ''}
                        </p>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        <Link href={`/invoices?new=1&matter=${selectedMatter.id}`} className="btn-secondary inline-flex items-center gap-1.5 py-1.5 text-xs">
                          <ReceiptText className="h-3.5 w-3.5" /> Invoice
                        </Link>
                        <Link href={`/signatures?new=1&matter=${selectedMatter.id}`} className="btn-secondary inline-flex items-center gap-1.5 py-1.5 text-xs">
                          <FileSignature className="h-3.5 w-3.5" /> Signature
                        </Link>
                        <button type="button" onClick={archiveMatter} className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-white px-2.5 py-1.5 text-xs font-medium text-red-600 hover:bg-red-50">
                          <Trash2 className="h-3.5 w-3.5" /> Archive
                        </button>
                      </div>
                    </div>

                    <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-4">
                      {[
                        { label: 'Documents', value: counts.documents, icon: FolderOpen },
                        { label: 'Events', value: counts.events, icon: CalendarDays },
                        { label: 'Invoices', value: counts.invoices, icon: ReceiptText },
                        { label: 'Unpaid', value: money(selectedMatter.unpaid_total || 0, selectedMatter.currency), icon: ClipboardList },
                      ].map((stat) => (
                        <div key={stat.label} className="rounded-xl bg-primary-50/60 px-3 py-2">
                          <stat.icon className="h-3.5 w-3.5 text-primary-400" />
                          <p className="mt-1 truncate text-sm font-bold text-primary-900">{stat.value}</p>
                          <p className="text-[10px] uppercase tracking-wide text-primary-400">{stat.label}</p>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="rounded-2xl border border-primary-100 bg-white p-3">
                    <Tabs
                      value={tab}
                      onChange={setTab}
                      items={[
                        { id: 'overview', label: 'Overview', icon: Briefcase },
                        { id: 'notes', label: 'Notes', icon: FileText, count: detail?.activity?.length || 0 },
                        { id: 'documents', label: 'Documents', icon: FolderOpen, count: counts.documents },
                        { id: 'events', label: 'Events', icon: CalendarDays, count: counts.events },
                        { id: 'invoices', label: 'Invoices', icon: ReceiptText, count: counts.invoices },
                        { id: 'signatures', label: 'Signatures', icon: FileSignature, count: counts.signatures },
                      ]}
                    />
                  </div>

                  {editing ? (
                    <Section title="Edit matter">
                      <MatterForm form={form} setForm={setForm} onSubmit={saveEdit} saving={saving} submitLabel="Save changes" onCancel={() => setEditing(false)} />
                    </Section>
                  ) : tab === 'overview' ? (
                    <div className="space-y-4">
                      <div className="grid gap-4 sm:grid-cols-2">
                        <Section title="Client">
                          <dl className="space-y-2 text-xs">
                            <Row icon={User} label="Name" value={selectedMatter.client_name || '—'} />
                            <Row icon={Mail} label="Email" value={selectedMatter.client_email || '—'} />
                            <Row icon={Phone} label="Phone" value={selectedMatter.client_phone || '—'} />
                            <Row icon={Briefcase} label="Company" value={selectedMatter.client_company || '—'} />
                          </dl>
                        </Section>
                        <Section title="Court & opposing party">
                          <dl className="space-y-2 text-xs">
                            <Row icon={MapPin} label="Court" value={selectedMatter.court || '—'} />
                            <Row icon={FileText} label="Case number" value={selectedMatter.case_number || '—'} />
                            <Row icon={User} label="Opposing party" value={selectedMatter.opposing_party || '—'} />
                            <Row icon={User} label="Opposing counsel" value={selectedMatter.opposing_counsel || '—'} />
                          </dl>
                        </Section>
                      </div>

                      <Section title="Client portal" subtitle="A private, read-only link for this client. No account needed.">
                        <div className="flex flex-wrap items-center gap-2">
                          <button
                            type="button"
                            onClick={togglePortal}
                            className={`inline-flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-semibold ${
                              selectedMatter.portal_enabled
                                ? 'border border-primary-200 bg-white text-primary-700 hover:bg-primary-50'
                                : 'bg-primary-800 text-white hover:bg-primary-900'
                            }`}
                          >
                            <Globe className="h-3.5 w-3.5" />
                            {selectedMatter.portal_enabled ? 'Portal is on — disable' : 'Enable client portal'}
                          </button>
                          {selectedMatter.portal_enabled && selectedMatter.portal_token ? (
                            <>
                              <CopyButton value={`${publicBase()}/portal/?t=${selectedMatter.portal_token}`} label="Copy portal link" />
                              <a
                                href={`/portal/?t=${selectedMatter.portal_token}`}
                                target="_blank"
                                rel="noreferrer"
                                className="text-[11px] font-medium text-primary-500 hover:underline"
                              >
                                Preview
                              </a>
                            </>
                          ) : null}
                        </div>
                        <p className="mt-2 text-[11px] text-primary-400">
                          Enable the portal to share the file status, visible documents, invoices and pending signatures.
                        </p>
                      </Section>

                      <Section title="File details">
                        <dl className="grid gap-3 text-xs sm:grid-cols-2">
                          <Row icon={Briefcase} label="Fee type" value={titleCase(selectedMatter.fee_type || 'fixed')} />
                          <Row icon={ClipboardList} label="Fee amount" value={money(selectedMatter.fee_amount, selectedMatter.currency)} />
                          <Row icon={CalendarDays} label="Opened" value={dateLabel(selectedMatter.opened_at, locale)} />
                          <Row icon={CalendarDays} label="Last update" value={dateTimeLabel(selectedMatter.updated_at, locale)} />
                        </dl>
                        {selectedMatter.description ? (
                          <div className="mt-3 rounded-xl bg-primary-50/50 p-3">
                            <p className="text-[10px] uppercase tracking-wide text-primary-400">Description</p>
                            <p className="mt-1 whitespace-pre-line text-xs leading-relaxed text-primary-700">{selectedMatter.description}</p>
                          </div>
                        ) : null}
                      </Section>

                      <Section title="Recent activity" action={<button type="button" onClick={() => setTab('notes')} className="text-[11px] font-medium text-primary-500 hover:text-primary-800">All notes</button>}>
                        {(detail?.activity || []).length === 0 ? (
                          <Empty icon={FileText} title="Nothing recorded yet" text="Notes, status changes, documents and payments appear here." />
                        ) : (
                          <ul className="space-y-2">
                            {(detail?.activity || []).slice(0, 6).map((item) => (
                              <li key={item.id} className="flex gap-2.5 rounded-xl border border-primary-100 px-3 py-2">
                                <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-accent-500" />
                                <div className="min-w-0 flex-1">
                                  <p className="text-xs font-semibold text-primary-900">{item.title}</p>
                                  {item.body ? <p className="mt-0.5 whitespace-pre-line text-[11px] text-primary-600">{item.body}</p> : null}
                                  <p className="mt-1 text-[10px] text-primary-400">{item.actor} · {dateTimeLabel(item.created_at, locale)}</p>
                                </div>
                              </li>
                            ))}
                          </ul>
                        )}
                      </Section>
                    </div>
                  ) : tab === 'notes' ? (
                    <div className="space-y-4">
                      <Section title="Add a note" subtitle="Notes are internal and never shown in the client portal.">
                        <form onSubmit={addNote} className="space-y-2">
                          <textarea value={noteText} onChange={(e) => setNoteText(e.target.value)} className={TEXTAREA} placeholder="Strategy, call summary, next step…" />
                          <div className="flex justify-end">
                            <button type="submit" disabled={!noteText.trim()} className="btn-primary py-2 text-xs disabled:opacity-50">Add note</button>
                          </div>
                        </form>
                      </Section>
                      <Section title="Timeline">
                        {(detail?.activity || []).length === 0 ? (
                          <Empty icon={FileText} title="No activity yet" />
                        ) : (
                          <ol className="relative space-y-3 border-s border-primary-100 ps-4">
                            {(detail?.activity || []).map((item) => (
                              <li key={item.id} className="relative">
                                <span className="absolute -start-[21px] top-1.5 h-2.5 w-2.5 rounded-full border-2 border-white bg-primary-300" />
                                <p className="text-xs font-semibold text-primary-900">{item.title}</p>
                                {item.body ? <p className="mt-0.5 whitespace-pre-line text-[11px] text-primary-600">{item.body}</p> : null}
                                <p className="mt-1 text-[10px] text-primary-400">{item.actor} · {dateTimeLabel(item.created_at, locale)}</p>
                              </li>
                            ))}
                          </ol>
                        )}
                      </Section>
                    </div>
                  ) : tab === 'documents' ? (
                    <div className="space-y-4">
                      <Section title="Upload a document">
                        <form onSubmit={uploadDocument} className="grid gap-3 sm:grid-cols-[1fr_160px]">
                          <Field label="File">
                            <input ref={fileRef} type="file" className={INPUT} />
                          </Field>
                          <Field label="Kind">
                            <select value={docKind} onChange={(e) => setDocKind(e.target.value)} className={SELECT}>
                              {DOCUMENT_KINDS.map((kind) => <option key={kind.id} value={kind.id}>{kind.label}</option>)}
                            </select>
                          </Field>
                          <Field label="Note" className="sm:col-span-2">
                            <input value={docNote} onChange={(e) => setDocNote(e.target.value)} className={INPUT} placeholder="Short description (optional)" />
                          </Field>
                          <label className="flex items-center gap-2 text-xs text-primary-600 sm:col-span-2">
                            <input type="checkbox" checked={docVisible} onChange={(e) => setDocVisible(e.target.checked)} className="h-4 w-4 rounded border-primary-300" />
                            Visible to the client in the portal
                          </label>
                          <div className="sm:col-span-2 flex justify-end">
                            <button type="submit" disabled={uploading} className="btn-primary inline-flex items-center gap-2 py-2 text-xs disabled:opacity-50">
                              {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}
                              Upload document
                            </button>
                          </div>
                        </form>
                      </Section>
                      <Section title="Documents" subtitle="Up to 100 MB per file. Client-visible files also appear in the portal.">
                        {related.documents.length === 0 ? (
                          <Empty icon={FolderOpen} title="No documents yet" text="Upload pleadings, evidence, contracts and correspondence." />
                        ) : (
                          <ul className="space-y-2">
                            {related.documents.map((doc) => (
                              <li key={doc.id} className="flex flex-wrap items-center gap-2 rounded-xl border border-primary-100 px-3 py-2.5">
                                <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary-50 text-primary-600">
                                  <FileText className="h-4 w-4" />
                                </span>
                                <div className="min-w-0 flex-1">
                                  <p className="truncate text-xs font-semibold text-primary-900">{doc.filename}</p>
                                  <p className="text-[10px] text-primary-400">
                                    {titleCase(doc.kind)} · {fileSize(doc.size)} · {dateLabel(doc.created_at, locale)}
                                    {doc.note ? ` · ${doc.note}` : ''}
                                  </p>
                                </div>
                                <button
                                  type="button"
                                  onClick={() => downloadFile(`/api/matters/${selectedMatter.id}/documents/${doc.id}/download`, doc.filename)}
                                  className="rounded-lg p-1.5 text-primary-500 hover:bg-primary-50 hover:text-primary-800"
                                  title="Download"
                                >
                                  <Download className="h-4 w-4" />
                                </button>
                                <button
                                  type="button"
                                  onClick={() => removeDocument(doc)}
                                  className="rounded-lg p-1.5 text-red-400 hover:bg-red-50 hover:text-red-600"
                                  title="Delete"
                                >
                                  <Trash2 className="h-4 w-4" />
                                </button>
                              </li>
                            ))}
                          </ul>
                        )}
                      </Section>
                    </div>
                  ) : tab === 'events' ? (
                    <div className="space-y-4">
                      <Section title="Add a hearing or appointment">
                        <form onSubmit={addEvent} className="grid gap-3 sm:grid-cols-2">
                          <Field label="Title" className="sm:col-span-2">
                            <input value={eventForm.title} onChange={(e) => setEventForm({ ...eventForm, title: e.target.value })} className={INPUT} placeholder="First hearing, filing, client meeting…" />
                          </Field>
                          <Field label="Date and time">
                            <input type="datetime-local" value={eventForm.starts_at} onChange={(e) => setEventForm({ ...eventForm, starts_at: e.target.value })} className={INPUT} />
                          </Field>
                          <Field label="Type">
                            <select value={eventForm.event_type} onChange={(e) => setEventForm({ ...eventForm, event_type: e.target.value })} className={SELECT}>
                              {EVENT_TYPES.map((type) => <option key={type.id} value={type.id}>{type.label}</option>)}
                            </select>
                          </Field>
                          <Field label="Court">
                            <input value={eventForm.court} onChange={(e) => setEventForm({ ...eventForm, court: e.target.value })} className={INPUT} placeholder={selectedMatter.court || 'Court'} />
                          </Field>
                          <Field label="Room">
                            <input value={eventForm.room} onChange={(e) => setEventForm({ ...eventForm, room: e.target.value })} className={INPUT} placeholder="Room / chamber" />
                          </Field>
                          <div className="sm:col-span-2 flex justify-end">
                            <button type="submit" className="btn-primary inline-flex items-center gap-2 py-2 text-xs">
                              <Plus className="h-3.5 w-3.5" /> Add to docket
                            </button>
                          </div>
                        </form>
                      </Section>
                      <Section title="Upcoming and past events">
                        {related.events.length === 0 ? (
                          <Empty icon={CalendarDays} title="Nothing scheduled" text="Add a hearing, filing or meeting to the matter." />
                        ) : (
                          <ul className="space-y-2">
                            {related.events.map((event) => (
                              <li key={event.id} className="flex flex-wrap items-center gap-3 rounded-xl border border-primary-100 px-3 py-2.5">
                                <span className={`flex h-10 w-10 shrink-0 flex-col items-center justify-center rounded-lg text-[10px] font-bold ${event.status === 'scheduled' ? 'bg-primary-50 text-primary-700' : 'bg-primary-100 text-primary-500'}`}>
                                  <CalendarDays className="h-3.5 w-3.5" />
                                  {dateLabel(event.starts_at, locale, false).split(' ')[0]}
                                </span>
                                <div className="min-w-0 flex-1">
                                  <p className="truncate text-xs font-semibold text-primary-900">{event.title}</p>
                                  <p className="text-[10px] text-primary-400">
                                    {event.event_type_label} · {dateTimeLabel(event.starts_at, locale)}
                                    {event.court ? ` · ${event.court}` : ''}
                                    {event.room ? ` · ${event.room}` : ''}
                                  </p>
                                </div>
                                <StatusPill status={event.status} />
                              </li>
                            ))}
                          </ul>
                        )}
                      </Section>
                      <Section title="Deadline calculator" subtitle="Algerian procedural presets, counted from notification or judgment. Always verify the applicable text.">
                        <form onSubmit={computeDeadline} className="grid gap-3 sm:grid-cols-2">
                          <Field label="Preset">
                            <select value={deadlinePreset} onChange={(e) => { setDeadlinePreset(e.target.value); if (e.target.value) setDeadlineDays('') }} className={SELECT}>
                              <option value="">Custom period</option>
                              {presets.map((preset) => <option key={preset.id} value={preset.id}>{preset.label} ({preset.days} days)</option>)}
                            </select>
                          </Field>
                          <Field label="Counted from" hint="Notification, judgment or service date.">
                            <input type="datetime-local" value={deadlineFrom} onChange={(e) => setDeadlineFrom(e.target.value)} className={INPUT} />
                          </Field>
                          {!deadlinePreset ? (
                            <Field label="Days">
                              <input type="number" min="1" max="3650" value={deadlineDays} onChange={(e) => setDeadlineDays(e.target.value)} className={INPUT} placeholder="30" />
                            </Field>
                          ) : null}
                          <label className="flex items-end gap-2 pb-2 text-xs text-primary-600">
                            <input type="checkbox" checked={deadlineBusiness} onChange={(e) => setDeadlineBusiness(e.target.checked)} className="h-4 w-4 rounded border-primary-300" />
                            Count working days only
                          </label>
                          <div className="sm:col-span-2 flex justify-end">
                            <button type="submit" className="btn-primary inline-flex items-center gap-2 py-2 text-xs">
                              <CalendarClock className="h-3.5 w-3.5" /> Calculate &amp; add
                            </button>
                          </div>
                        </form>
                        {deadlineResult ? (
                          <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                            <p className="font-semibold">{deadlineResult.label} — due {dateLabel(deadlineResult.due, locale)} at {String(deadlineResult.due || '').slice(11, 16)}</p>
                            <p className="mt-1 text-[11px]">{deadlineResult.note}</p>
                            <p className="mt-1 text-[10px] text-amber-700">{deadlineResult.disclaimer}</p>
                          </div>
                        ) : null}
                      </Section>
                    </div>
                  ) : tab === 'invoices' ? (
                    <Section
                      title="Invoices"
                      subtitle="Bill the client from this matter and collect payment."
                      action={<Link href={`/invoices?new=1&matter=${selectedMatter.id}`} className="btn-primary inline-flex items-center gap-1.5 py-1.5 text-xs"><Plus className="h-3.5 w-3.5" /> New invoice</Link>}
                    >
                      {related.invoices.length === 0 ? (
                        <Empty icon={ReceiptText} title="No invoices yet" text="Create an invoice with line items, tax and a due date." />
                      ) : (
                        <ul className="space-y-2">
                          {related.invoices.map((invoice) => (
                            <li key={invoice.id} className="flex flex-wrap items-center gap-2 rounded-xl border border-primary-100 px-3 py-2.5">
                              <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary-50 text-primary-600"><ReceiptText className="h-4 w-4" /></span>
                              <div className="min-w-0 flex-1">
                                <p className="text-xs font-semibold text-primary-900">{invoice.number}</p>
                                <p className="text-[10px] text-primary-400">
                                  {money(invoice.total, invoice.currency)}
                                  {invoice.due_at ? ` · due ${dateLabel(invoice.due_at, locale)}` : ''}
                                  {invoice.paid_at ? ` · paid ${dateLabel(invoice.paid_at, locale)}` : ''}
                                </p>
                              </div>
                              <StatusPill status={invoice.status} />
                              <Link href={`/invoices?i=${invoice.id}`} className="inline-flex items-center gap-0.5 text-[11px] font-medium text-primary-500 hover:text-primary-800">
                                Open <ChevronRight className="h-3 w-3" />
                              </Link>
                            </li>
                          ))}
                        </ul>
                      )}
                    </Section>
                  ) : (
                    <Section
                      title="Signature requests"
                      subtitle="Engagement letters, retainers and settlements. Simple e-signature with an audit trail."
                      action={<Link href={`/signatures?new=1&matter=${selectedMatter.id}`} className="btn-primary inline-flex items-center gap-1.5 py-1.5 text-xs"><Plus className="h-3.5 w-3.5" /> New request</Link>}
                    >
                      {related.signatures.length === 0 ? (
                        <Empty icon={FileSignature} title="No signature requests" text="Send a document to the client for signature and keep the certificate in the file." />
                      ) : (
                        <ul className="space-y-2">
                          {related.signatures.map((signature) => (
                            <li key={signature.id} className="flex flex-wrap items-center gap-2 rounded-xl border border-primary-100 px-3 py-2.5">
                              <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary-50 text-primary-600"><FileSignature className="h-4 w-4" /></span>
                              <div className="min-w-0 flex-1">
                                <p className="truncate text-xs font-semibold text-primary-900">{signature.title}</p>
                                <p className="text-[10px] text-primary-400">
                                  {signature.signer_name}
                                  {signature.signed_at ? ` · signed ${dateLabel(signature.signed_at, locale)}` : ''}
                                </p>
                              </div>
                              <StatusPill status={signature.status} />
                              {signature.token ? <CopyButton value={`${publicBase()}/sign/?t=${signature.token}`} label="Signing link" /> : null}
                              {signature.status === 'signed' && signature.token ? (
                                <a
                                  href={`/api/signatures/public/${signature.token}/certificate`}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="text-[11px] font-medium text-primary-500 hover:underline"
                                >
                                  Certificate
                                </a>
                              ) : null}
                            </li>
                          ))}
                        </ul>
                      )}
                    </Section>
                  )}
                </div>
              )}
            </div>
          ) : (
            <div className="space-y-4">
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {[
                  { label: 'Total matters', value: matters.length, icon: Briefcase },
                  { label: 'Active', value: matters.filter((m) => ['active', 'hearing', 'pending'].includes(m.status)).length, icon: CalendarClock },
                  { label: 'Documents', value: matters.reduce((sum, m) => sum + (m.document_count || 0), 0), icon: FolderOpen },
                  { label: 'Upcoming', value: matters.reduce((sum, m) => sum + (m.upcoming_count || 0), 0), icon: CalendarDays },
                ].map((stat) => (
                  <div key={stat.label} className="rounded-2xl border border-primary-100 bg-white p-4">
                    <stat.icon className="h-4 w-4 text-primary-400" />
                    <p className="mt-2 text-2xl font-bold text-primary-900">{stat.value}</p>
                    <p className="text-[10px] uppercase tracking-wide text-primary-400">{stat.label}</p>
                  </div>
                ))}
              </div>
              <Section title="All matters" subtitle="Select a matter to open its file.">
                {matters.length === 0 ? (
                  <Empty
                    icon={Briefcase}
                    title="No matters yet"
                    text="Open a matter to link the client, court, documents, deadlines, invoices and signatures."
                    action={<button type="button" onClick={openCreate} className="btn-primary inline-flex items-center gap-1.5 py-2 text-xs"><Plus className="h-3.5 w-3.5" /> Open your first matter</button>}
                  />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full min-w-[720px] text-left text-xs">
                      <thead>
                        <tr className="border-b border-primary-100 text-[10px] uppercase tracking-wide text-primary-400">
                          <th className="py-2 pe-3 font-semibold">Matter</th>
                          <th className="py-2 pe-3 font-semibold">Client</th>
                          <th className="py-2 pe-3 font-semibold">Court</th>
                          <th className="py-2 pe-3 font-semibold">Status</th>
                          <th className="py-2 pe-3 font-semibold">Next</th>
                          <th className="py-2 font-semibold" />
                        </tr>
                      </thead>
                      <tbody>
                        {matters.map((matter) => (
                          <tr key={matter.id} className="border-b border-primary-50 last:border-0 hover:bg-primary-50/40">
                            <td className="py-2.5 pe-3">
                              <button type="button" onClick={() => openMatter(matter.id)} className="text-left">
                                <span className="block font-semibold text-primary-900">{matter.title}</span>
                                <span className="text-[10px] text-primary-400">{matter.reference} · {categoryLabel(matter.category)}</span>
                              </button>
                            </td>
                            <td className="py-2.5 pe-3 text-primary-600">{matter.client_name || '—'}</td>
                            <td className="py-2.5 pe-3 text-primary-600">{matter.court || '—'}</td>
                            <td className="py-2.5 pe-3"><StatusPill status={matter.status} /></td>
                            <td className="py-2.5 pe-3 text-primary-600">{matter.upcoming_count ? `${matter.upcoming_count} event${matter.upcoming_count === 1 ? '' : 's'}` : '—'}</td>
                            <td className="py-2.5 text-right">
                              <button type="button" onClick={() => openMatter(matter.id)} className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-primary-500 hover:text-primary-800">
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
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function Row({ icon: Icon, label, value }) {
  return (
    <div className="flex items-start gap-2">
      <Icon className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary-300" />
      <div className="min-w-0 flex-1">
        <dt className="text-[10px] uppercase tracking-wide text-primary-400">{label}</dt>
        <dd className="truncate text-xs font-medium text-primary-800">{value}</dd>
      </div>
    </div>
  )
}

function MatterForm({ form, setForm, onSubmit, saving, submitLabel, onCancel }) {
  const set = (key) => (event) => setForm((prev) => ({ ...prev, [key]: event.target.value }))
  return (
    <form onSubmit={onSubmit} className="grid gap-3 sm:grid-cols-2">
      <Field label="Title" className="sm:col-span-2">
        <input value={form.title} onChange={set('title')} className={INPUT} placeholder="Alpha SARL v Beta SARL" required />
      </Field>
      <Field label="Category">
        <select value={form.category} onChange={set('category')} className={SELECT}>
          {MATTER_CATEGORIES.map((category) => <option key={category.id} value={category.id}>{category.label}</option>)}
        </select>
      </Field>
      <Field label="Status">
        <select value={form.status} onChange={set('status')} className={SELECT}>
          {MATTER_STATUSES.map((status) => <option key={status.id} value={status.id}>{status.label}</option>)}
        </select>
      </Field>
      <Field label="Client name">
        <input value={form.client_name} onChange={set('client_name')} className={INPUT} placeholder="Client or company" />
      </Field>
      <Field label="Client email">
        <input type="email" value={form.client_email} onChange={set('client_email')} className={INPUT} placeholder="client@example.com" />
      </Field>
      <Field label="Client phone">
        <input value={form.client_phone} onChange={set('client_phone')} className={INPUT} placeholder="+213…" />
      </Field>
      <Field label="Company">
        <input value={form.client_company} onChange={set('client_company')} className={INPUT} placeholder="Registered company (optional)" />
      </Field>
      <Field label="Opposing party">
        <input value={form.opposing_party} onChange={set('opposing_party')} className={INPUT} />
      </Field>
      <Field label="Opposing counsel">
        <input value={form.opposing_counsel} onChange={set('opposing_counsel')} className={INPUT} />
      </Field>
      <Field label="Court">
        <input value={form.court} onChange={set('court')} className={INPUT} placeholder="Tribunal de commerce d'Alger" />
      </Field>
      <Field label="Case number">
        <input value={form.case_number} onChange={set('case_number')} className={INPUT} />
      </Field>
      <Field label="Fee amount">
        <input type="number" min="0" step="0.01" value={form.fee_amount} onChange={set('fee_amount')} className={INPUT} placeholder="0" />
      </Field>
      <Field label="Fee type">
        <select value={form.fee_type} onChange={set('fee_type')} className={SELECT}>
          <option value="fixed">Fixed fee</option>
          <option value="hourly">Hourly</option>
          <option value="retainer">Retainer</option>
          <option value="contingency">Contingency</option>
        </select>
      </Field>
      <Field label="Priority">
        <select value={form.priority} onChange={set('priority')} className={SELECT}>
          {PRIORITIES.map((priority) => <option key={priority} value={priority}>{titleCase(priority)}</option>)}
        </select>
      </Field>
      <Field label="Description" className="sm:col-span-2">
        <textarea value={form.description} onChange={set('description')} className={TEXTAREA} placeholder="Facts, strategy, key dates…" />
      </Field>
      <div className="sm:col-span-2 flex flex-wrap justify-end gap-2">
        {onCancel ? <button type="button" onClick={onCancel} className="btn-secondary py-2 text-sm">Cancel</button> : null}
        <button type="submit" disabled={saving} className="btn-primary inline-flex items-center gap-2 py-2 text-sm disabled:opacity-50">
          {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />}
          {submitLabel}
        </button>
      </div>
    </form>
  )
}
