'use client'

import { useCallback, useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import {
  ArrowRight,
  Briefcase,
  ClipboardList,
  FileText,
  FolderOpen,
  Loader2,
  ReceiptText,
  Rss,
  Search,
  UserRound,
} from 'lucide-react'
import { api, getStoredUser, getToken } from '@/lib/api'
import { useI18n } from '@/lib/i18n'
import { localeFor } from '@/lib/locale'
import { dateLabel, money, readParam } from '@/lib/practice'
import StatusPill from '@/components/practice/StatusPill'
import { Empty, INPUT, Notice, Section, Spinner } from '@/components/practice/PracticeUI'

export default function SearchPage() {
  const router = useRouter()
  const { lang } = useI18n()
  const locale = localeFor(lang)

  const [user, setUser] = useState(null)
  const [booting, setBooting] = useState(true)
  const [query, setQuery] = useState('')
  const [submitted, setSubmitted] = useState('')
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!getToken()) {
      router.replace('/login')
      return
    }
    setUser(getStoredUser())
    const initial = readParam('q')
    if (initial) {
      setQuery(initial)
      setSubmitted(initial)
    }
    setBooting(false)
  }, [router])

  const run = useCallback(async (value) => {
    const needle = (value || '').trim()
    if (needle.length < 2) {
      setResults(null)
      setError('Type at least two characters.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const data = await api(`/api/search?q=${encodeURIComponent(needle)}`)
      setResults(data)
    } catch (err) {
      setResults(null)
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (submitted) run(submitted)
  }, [submitted, run])

  const submit = (event) => {
    event.preventDefault()
    const needle = query.trim()
    if (!needle) return
    setSubmitted(needle)
    window.history.replaceState({}, '', `/search/?q=${encodeURIComponent(needle)}`)
  }

  if (booting || !user) return <Spinner label="Opening search…" />

  const groups = results
    ? [
        {
          id: 'matters',
          title: 'Matters',
          icon: Briefcase,
          items: results.matters || [],
          href: '/matters',
          render: (row) => ({
            href: `/matters?m=${row.id}`,
            title: row.title,
            meta: `${row.reference || `#${row.id}`} · ${row.client_name || 'No client'}${row.court ? ` · ${row.court}` : ''}`,
            pill: row.status,
          }),
        },
        {
          id: 'documents',
          title: 'Documents',
          icon: FolderOpen,
          items: results.documents || [],
          href: '/matters',
          render: (row) => ({
            href: `/matters?m=${row.matter_id}`,
            title: row.filename,
            meta: `${row.matter_title} · ${row.kind}${row.created_at ? ` · ${dateLabel(row.created_at, locale)}` : ''}`,
          }),
        },
        {
          id: 'invoices',
          title: 'Invoices',
          icon: ReceiptText,
          items: results.invoices || [],
          href: '/invoices',
          render: (row) => ({
            href: `/invoices?i=${row.id}`,
            title: row.number,
            meta: `${row.client_name || 'No client'} · ${money(row.total, row.currency)}`,
            pill: row.status,
          }),
        },
        {
          id: 'intakes',
          title: 'Client requests',
          icon: ClipboardList,
          items: results.intakes || [],
          href: '/clients',
          render: (row) => ({
            href: `/clients?intake=${row.id}`,
            title: row.subject,
            meta: `${row.name}${row.created_at ? ` · ${dateLabel(row.created_at, locale)}` : ''}`,
            pill: row.status,
          }),
        },
        {
          id: 'lawyers',
          title: 'Lawyers',
          icon: UserRound,
          items: results.lawyers || [],
          href: '/directory',
          render: (row) => ({
            href: `/lawyers?u=${row.username}`,
            title: row.full_name,
            meta: `${row.headline}${row.firm_name ? ` · ${row.firm_name}` : ''}${row.location ? ` · ${row.location}` : ''}`,
            badge: row.is_verified ? 'verified' : '',
          }),
        },
        {
          id: 'posts',
          title: 'Legal posts',
          icon: Rss,
          items: results.posts || [],
          href: '/feed',
          render: (row) => ({
            href: '/feed',
            title: row.title || row.excerpt || 'Post',
            meta: `${row.author}${row.created_at ? ` · ${dateLabel(row.created_at, locale)}` : ''}`,
          }),
        },
      ].filter((group) => group.items.length > 0)
    : []

  return (
    <div className="min-h-screen bg-gradient-hero py-8">
      <div className="container mx-auto max-w-4xl px-4">
        <div className="mb-5">
          <h1 className="font-serif text-2xl font-bold text-primary-900">Search</h1>
          <p className="mt-0.5 text-sm text-primary-500">
            One box across matters, documents, invoices, client requests and colleagues.
          </p>
        </div>

        <form onSubmit={submit} className="mb-5 rounded-2xl border border-primary-100 bg-white p-3">
          <div className="flex gap-2">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute start-3 top-1/2 h-4 w-4 -translate-y-1/2 text-primary-300" />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                className={`${INPUT} py-2.5 ps-9`}
                placeholder="Search a client, a case number, a document, a colleague…"
                autoFocus
              />
            </div>
            <button type="submit" disabled={loading} className="btn-primary inline-flex items-center gap-2 px-4 py-2 text-sm disabled:opacity-50">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
              Search
            </button>
          </div>
        </form>

        <Notice tone="error" onClose={() => setError('')}>{error}</Notice>

        {loading ? (
          <Section><Spinner label="Searching…" /></Section>
        ) : !submitted ? (
          <Section title="Start typing" subtitle="Search is scoped to what you are allowed to see.">
            <div className="grid gap-2 sm:grid-cols-3">
              {[
                { label: 'A client name', text: 'Find every matter, invoice and request for one client.' },
                { label: 'A reference', text: 'Open a file from its matter reference or invoice number.' },
                { label: 'A colleague', text: 'Find a lawyer by name, firm, city or practice area.' },
              ].map((tip) => (
                <div key={tip.label} className="rounded-xl border border-primary-100 p-3">
                  <p className="text-xs font-semibold text-primary-900">{tip.label}</p>
                  <p className="mt-0.5 text-[11px] text-primary-500">{tip.text}</p>
                </div>
              ))}
            </div>
          </Section>
        ) : !results ? (
          <Section><Empty icon={Search} title="No search yet" text="Run a search to see results." /></Section>
        ) : results.total === 0 ? (
          <Section>
            <Empty
              icon={Search}
              title={`No results for “${results.query}”`}
              text="Try a shorter term, a client name, a reference, or a colleague’s name."
            />
          </Section>
        ) : (
          <div className="space-y-4">
            <p className="text-[11px] text-primary-400">
              {results.total} result{results.total === 1 ? '' : 's'} for <span className="font-semibold text-primary-700">“{results.query}”</span>
            </p>
            {groups.map((group) => (
              <Section
                key={group.id}
                title={group.title}
                action={
                  <Link href={group.href} className="inline-flex items-center gap-0.5 text-[11px] font-medium text-primary-500 hover:text-primary-800">
                    Open <ArrowRight className="h-3 w-3" />
                  </Link>
                }
              >
                <ul className="space-y-1.5">
                  {group.items.map((row, index) => {
                    const item = group.render(row)
                    return (
                      <li key={`${group.id}-${row.id || index}`}>
                        <Link
                          href={item.href}
                          className="flex flex-wrap items-center gap-2 rounded-xl border border-primary-100 px-3 py-2.5 transition-colors hover:border-primary-200 hover:bg-primary-50/40"
                        >
                          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-50 text-primary-600">
                            <group.icon className="h-3.5 w-3.5" />
                          </span>
                          <div className="min-w-0 flex-1">
                            <p className="truncate text-xs font-semibold text-primary-900" {...(group.id === 'lawyers' ? { 'data-no-translate': true } : {})}>
                              {item.title}
                            </p>
                            <p className="truncate text-[10px] text-primary-400">{item.meta}</p>
                          </div>
                          {item.badge === 'verified' ? (
                            <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                              Verified
                            </span>
                          ) : null}
                          {item.pill ? <StatusPill status={item.pill} /> : null}
                          <ArrowRight className="h-3.5 w-3.5 text-primary-300" />
                        </Link>
                      </li>
                    )
                  })}
                </ul>
              </Section>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
