'use client'

import { useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { Loader2, Send, Search, Scale, FolderLock, UserPlus, Paperclip, X, ShieldCheck, FolderLock as FolderIcon } from 'lucide-react'
import { api, getStoredUser, getToken } from '@/lib/api'
import { formatBytes } from '@/lib/ui'
import { initials, avatarColor } from '@/lib/ui'
import PostCard from '@/components/PostCard'

const CATEGORIES = ['All', 'Legal update', 'Case law', 'Contract', 'Court practice', 'Question', 'Opinion', 'Firm news']

export default function Feed() {
  const router = useRouter()
  const [user, setUser] = useState(null)
  const [posts, setPosts] = useState([])
  const [loading, setLoading] = useState(true)
  const [category, setCategory] = useState('All')
  const [search, setSearch] = useState('')
  const [composer, setComposer] = useState({ title: '', body: '', category: 'Legal update' })
  const [publishing, setPublishing] = useState(false)
  const [error, setError] = useState('')
  const [lawyers, setLawyers] = useState([])
  const [files, setFiles] = useState([])
  const isGuest = user?.role === 'guest'

  useEffect(() => {
    if (!getToken()) {
      router.replace('/login')
      return
    }
    setUser(getStoredUser())
  }, [router])

  const loadFeed = async (opts = {}) => {
    setLoading(true)
    setError('')
    try {
      const params = new URLSearchParams()
      const cat = opts.category ?? category
      const q = opts.search ?? search
      if (cat && cat !== 'All') params.set('category', cat)
      if (q) params.set('q', q)
      const data = await api(`/api/feed?${params.toString()}`)
      setPosts(data.posts)
    } catch (err) {
      if (err.status === 401) router.replace('/login')
      else setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (!getToken()) return
    loadFeed()
    api('/api/lawyers').then((d) => setLawyers(d.lawyers.slice(0, 4))).catch(() => {})
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const publish = async (e) => {
    e.preventDefault()
    if (composer.body.trim().length < 10) {
      setError('Write at least 10 characters about the legal point you want to share.')
      return
    }
    setPublishing(true)
    setError('')
    try {
      const form = new FormData()
      form.set('title', composer.title)
      form.set('body', composer.body)
      form.set('category', composer.category)
      files.forEach((f) => form.append('attachments', f))
      const data = await api('/api/feed', { method: 'POST', formData: form })
      setPosts((prev) => [data.post, ...prev])
      setComposer({ title: '', body: '', category: 'Legal update' })
      setFiles([])
    } catch (err) {
      setError(err.message)
    } finally {
      setPublishing(false)
    }
  }

  const filtered = useMemo(() => posts, [posts])

  return (
    <div className="bg-gradient-hero min-h-screen py-8">
      <div className="container mx-auto px-4">
        <div className="grid lg:grid-cols-[1fr_300px] gap-6">
          <div>
            <div className="mb-6">
              <h1 className="text-3xl font-serif font-bold text-primary-900">The legal feed</h1>
              <p className="text-primary-500 text-sm mt-1">Case notes, rulings and practice questions from licensed lawyers.</p>
            </div>

            {isGuest ? (
              <div className="bg-white rounded-xl border border-primary-100 p-5 mb-6 flex items-start gap-3">
                <ShieldCheck className="w-5 h-5 text-accent-600 mt-0.5 shrink-0" />
                <div>
                  <p className="text-sm font-semibold text-primary-900">You are browsing as a guest</p>
                  <p className="text-xs text-primary-500 mt-1 leading-relaxed">
                    Guests (people and companies) can read the legal feed and message any lawyer, but publishing,
                    endorsing and replying are reserved for licensed lawyers.
                  </p>
                  <Link href="/register" className="inline-block text-xs text-primary-700 font-semibold hover:underline mt-2">
                    Join as a lawyer →
                  </Link>
                </div>
              </div>
            ) : (
            <form onSubmit={publish} className="bg-white rounded-xl border border-primary-100 p-5 mb-6">
              <div className="flex items-start gap-3">
                <span className={`w-10 h-10 rounded-full ${avatarColor(user?.username)} text-white text-sm font-semibold flex items-center justify-center shrink-0`}>
                  {initials(user?.full_name)}
                </span>
                <div className="flex-1 space-y-3">
                  <input
                    value={composer.title}
                    onChange={(e) => setComposer({ ...composer, title: e.target.value })}
                    placeholder="Title of your legal note (optional)"
                    className="w-full px-3 py-2 text-sm font-medium border border-primary-100 rounded-lg focus:ring-2 focus:ring-primary-600 focus:border-primary-600 outline-none"
                  />
                  <textarea
                    value={composer.body}
                    onChange={(e) => setComposer({ ...composer, body: e.target.value })}
                    rows={3}
                    placeholder="Share a legal update, a ruling, a contract point or a question for colleagues…"
                    className="w-full px-3 py-2 text-sm border border-primary-100 rounded-lg focus:ring-2 focus:ring-primary-600 focus:border-primary-600 outline-none resize-y"
                  />
                  {files.length > 0 && (
                    <ul className="flex flex-wrap gap-2">
                      {files.map((f, i) => (
                        <li key={i} className="flex items-center gap-2 text-xs bg-primary-50 border border-primary-100 rounded-lg px-2 py-1">
                          <span className="text-primary-700 max-w-[180px] truncate">{f.name}</span>
                          <span className="text-primary-400">{formatBytes(f.size)}</span>
                          <button type="button" onClick={() => setFiles((prev) => prev.filter((_, j) => j !== i))} className="text-primary-300 hover:text-red-600">
                            <X className="w-3.5 h-3.5" />
                          </button>
                        </li>
                      ))}
                    </ul>
                  )}
                  <div className="flex flex-wrap items-center gap-2">
                    <select
                      value={composer.category}
                      onChange={(e) => setComposer({ ...composer, category: e.target.value })}
                      className="text-xs border border-primary-200 rounded-lg px-2 py-1.5 text-primary-700"
                    >
                      {CATEGORIES.filter((c) => c !== 'All').map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                    <label className="text-xs flex items-center gap-1.5 cursor-pointer bg-white border border-primary-200 rounded-lg px-2 py-1.5 text-primary-700 hover:border-primary-400 transition-colors">
                      <Paperclip className="w-3.5 h-3.5" /> Attach
                      <input
                        type="file"
                        multiple
                        className="hidden"
                        accept="image/*,.pdf,.doc,.docx,.txt,.xls,.xlsx,.zip"
                        onChange={(e) => { setFiles((prev) => [...prev, ...Array.from(e.target.files || [])].slice(0, 10)); e.target.value = '' }}
                      />
                    </label>
                    <span className="text-xs text-primary-400 flex-1">Images, PDFs and documents only. Legal content only.</span>
                    <button type="submit" disabled={publishing} className="btn-primary text-sm py-2 px-4 flex items-center gap-2 disabled:opacity-60">
                      {publishing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />} Publish
                    </button>
                  </div>
                </div>
              </div>
            </form>
            )}

            <div className="flex flex-wrap items-center gap-2 mb-5">
              <div className="relative flex-1 min-w-[200px]">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-primary-300" />
                <input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  onKeyDown={(e) => { if (e.key === 'Enter') loadFeed() }}
                  placeholder="Search posts…"
                  className="w-full pl-9 pr-3 py-2 text-sm bg-white border border-primary-100 rounded-lg focus:ring-2 focus:ring-primary-600 outline-none"
                />
              </div>
              {CATEGORIES.map((c) => (
                <button
                  key={c}
                  onClick={() => { setCategory(c); loadFeed({ category: c }) }}
                  className={`text-xs px-3 py-2 rounded-lg border transition-colors ${
                    category === c ? 'bg-primary-800 text-white border-primary-800' : 'bg-white text-primary-600 border-primary-100 hover:border-primary-300'
                  }`}
                >
                  {c}
                </button>
              ))}
            </div>

            {error && <div className="bg-red-50 border border-red-100 text-red-700 text-sm rounded-lg p-3 mb-4">{error}</div>}

            {loading ? (
              <div className="flex items-center justify-center py-16 text-primary-400">
                <Loader2 className="w-5 h-5 animate-spin mr-2" /> Loading the feed…
              </div>
            ) : filtered.length === 0 ? (
              <div className="bg-white rounded-xl border border-primary-100 p-12 text-center">
                <Scale className="w-8 h-8 text-primary-200 mx-auto mb-3" />
                <p className="text-primary-700 font-medium">No posts here yet</p>
                <p className="text-sm text-primary-400 mt-1">Publish the first legal note in this category.</p>
              </div>
            ) : (
              <div className="space-y-4">
                {filtered.map((post) => (
                  <PostCard
                    key={post.id}
                    post={post}
                    currentUser={user}
                    onDeleted={(id) => setPosts((prev) => prev.filter((p) => p.id !== id))}
                  />
                ))}
              </div>
            )}
          </div>

          <aside className="space-y-4">
            <div className="bg-white rounded-xl border border-primary-100 p-5">
              <div className="flex items-center gap-3">
                <span className={`w-11 h-11 rounded-full ${avatarColor(user?.username)} text-white text-sm font-semibold flex items-center justify-center`}>
                  {initials(user?.full_name)}
                </span>
                <div className="min-w-0">
                  <Link href={`/lawyers?u=${user?.username}`} className="font-semibold text-primary-900 hover:underline block truncate">{user?.full_name}</Link>
                  <p className="text-xs text-primary-500 truncate">{user?.headline}</p>
                </div>
              </div>
              <div className="mt-4 grid grid-cols-2 gap-2 text-center">
                <Link href="/workspace" className="bg-primary-50 rounded-lg py-2 text-xs font-medium text-primary-700 hover:bg-primary-100 transition-colors">Workspace</Link>
                <Link href={`/lawyers?u=${user?.username}`} className="bg-primary-50 rounded-lg py-2 text-xs font-medium text-primary-700 hover:bg-primary-100 transition-colors">My profile</Link>
              </div>
            </div>

            {!isGuest && (
              <div className="bg-primary-900 rounded-xl p-5 text-white">
                <FolderIcon className="w-5 h-5 text-accent-400 mb-2" />
                <h3 className="font-semibold text-sm mb-1">FileManager</h3>
                <p className="text-xs text-primary-300 leading-relaxed mb-3">Convert and organise case documents. Files stay on this device.</p>
                <Link href="/workspace" className="inline-block bg-accent-500 text-primary-950 text-xs font-semibold px-3 py-2 rounded-lg hover:bg-accent-400 transition-colors">
                  Open FileManager
                </Link>
              </div>
            )}

            <div className="bg-white rounded-xl border border-primary-100 p-5">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-semibold text-sm text-primary-900">Colleagues</h3>
                <Link href="/directory" className="text-xs text-primary-500 hover:text-primary-800">See all</Link>
              </div>
              <ul className="space-y-3">
                {lawyers.map((lawyer) => (
                  <li key={lawyer.username}>
                    <Link href={`/lawyers?u=${lawyer.username}`} className="flex items-center gap-2.5 group">
                      <span className={`w-8 h-8 rounded-full ${avatarColor(lawyer.username)} text-white text-[11px] font-semibold flex items-center justify-center`}>
                        {initials(lawyer.full_name)}
                      </span>
                      <span className="min-w-0">
                        <span className="block text-xs font-medium text-primary-900 truncate group-hover:underline">{lawyer.full_name}</span>
                        <span className="block text-[11px] text-primary-400 truncate">{lawyer.practice_areas[0] || lawyer.headline}</span>
                      </span>
                    </Link>
                  </li>
                ))}
                {lawyers.length === 0 && (
                  <li className="text-xs text-primary-400 flex items-center gap-1"><UserPlus className="w-3 h-3" /> No colleagues yet</li>
                )}
              </ul>
            </div>
          </aside>
        </div>
      </div>
    </div>
  )
}
