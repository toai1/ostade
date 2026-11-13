'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { Loader2, Send, Newspaper, FolderLock, UserCog, Check, Save, ArrowRight } from 'lucide-react'
import { api, getStoredUser, getToken, setStoredUser } from '@/lib/api'
import { initials, avatarColor } from '@/lib/ui'
import PostCard from '@/components/PostCard'

const CATEGORIES = ['Legal update', 'Case law', 'Contract', 'Court practice', 'Question', 'Opinion', 'Firm news']
const JURISDICTIONS = [
  'Algeria', 'Morocco', 'Tunisia', 'Egypt', 'Jordan', 'Lebanon', 'Saudi Arabia', 'United Arab Emirates',
  'Qatar', 'Kuwait', 'France', 'Belgium', 'United Kingdom', 'United States', 'Canada', 'Other',
]

const TABS = [
  { id: 'posts', label: 'My legal posts', icon: Newspaper },
  { id: 'profile', label: 'My profile', icon: UserCog },
]

export default function Workspace() {
  const router = useRouter()
  const [user, setUser] = useState(null)
  const [tab, setTab] = useState('posts')

  const [posts, setPosts] = useState([])
  const [postsLoading, setPostsLoading] = useState(true)
  const [composer, setComposer] = useState({ title: '', body: '', category: 'Legal update' })
  const [publishing, setPublishing] = useState(false)

  const [profile, setProfile] = useState(null)
  const [savingProfile, setSavingProfile] = useState(false)
  const [savedProfile, setSavedProfile] = useState(false)

  const [error, setError] = useState('')

  useEffect(() => {
    if (!getToken()) {
      router.replace('/login')
      return
    }
    const current = getStoredUser()
    setUser(current)
    if (typeof window !== 'undefined') {
      const requested = new URLSearchParams(window.location.search).get('tab')
      if (TABS.some((t) => t.id === requested)) setTab(requested)
    }
    loadMine(current)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const loadMine = async (current) => {
    setPostsLoading(true)
    try {
      const data = await api(`/api/feed?username=${current?.username}`)
      setPosts(data.posts)
      const me = await api('/api/lawyers/me/profile')
      setProfile({
        full_name: me.lawyer.full_name || '',
        headline: me.lawyer.headline || '',
        bio: me.lawyer.bio || '',
        bar_number: me.lawyer.bar_number || '',
        jurisdiction: me.lawyer.jurisdiction || '',
        location: me.lawyer.location || '',
        practice_areas: (me.lawyer.practice_areas || []).join(', '),
        firm_name: me.lawyer.firm_name || '',
        languages: (me.lawyer.languages || []).join(', '),
        years_experience: me.lawyer.years_experience ?? '',
        website: me.lawyer.website || '',
      })
    } catch (err) {
      if (err.status === 401) router.replace('/login')
      else setError(err.message)
    } finally {
      setPostsLoading(false)
    }
  }

  const publish = async (e) => {
    e.preventDefault()
    if (composer.body.trim().length < 10) {
      setError('Write at least 10 characters about the legal point you are sharing.')
      return
    }
    setPublishing(true)
    setError('')
    try {
      const data = await api('/api/feed', { method: 'POST', body: composer })
      setPosts((prev) => [data.post, ...prev])
      setComposer({ title: '', body: '', category: 'Legal update' })
    } catch (err) {
      setError(err.message)
    } finally {
      setPublishing(false)
    }
  }

  const saveProfile = async (e) => {
    e.preventDefault()
    setSavingProfile(true)
    setSavedProfile(false)
    setError('')
    try {
      const splitList = (value) =>
        String(value || '')
          .split(',')
          .map((a) => a.trim())
          .filter(Boolean)
      const years =
        profile.years_experience === '' || profile.years_experience === null || profile.years_experience === undefined
          ? null
          : Number(profile.years_experience)
      const data = await api('/api/lawyers/me/profile', {
        method: 'PUT',
        body: {
          ...profile,
          practice_areas: splitList(profile.practice_areas),
          languages: splitList(profile.languages),
          years_experience: Number.isFinite(years) ? years : null,
        },
      })
      const updated = { ...user, ...data.lawyer }
      setUser(updated)
      setStoredUser(updated)
      window.dispatchEvent(new Event('mizan-session'))
      setSavedProfile(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setSavingProfile(false)
    }
  }

  const field = 'w-full px-3 py-2.5 border border-primary-200 rounded-lg text-sm text-primary-900 focus:ring-2 focus:ring-primary-600 focus:border-primary-600 outline-none'

  return (
    <div className="bg-gradient-hero min-h-screen py-8">
      <div className="container mx-auto px-4">
        <div className="bg-white rounded-2xl border border-primary-100 p-6 mb-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <span className={`w-14 h-14 rounded-2xl ${avatarColor(user?.username)} text-white text-lg font-semibold flex items-center justify-center`}>
                {initials(user?.full_name)}
              </span>
              <div>
                <h1 className="text-2xl font-serif font-bold text-primary-900">Your workspace</h1>
                <p className="text-sm text-primary-500">
                  {user?.full_name ? <span data-no-translate>{user.full_name}</span> : null}
                  {user?.headline ? <> · <span>{user.headline}</span></> : null}
                  {user?.jurisdiction ? <> · <span data-no-translate>{user.jurisdiction}</span></> : null}
                </p>
              </div>
            </div>
            <div className="flex gap-2">
              <Link href={`/lawyers?u=${user?.username}`} className="btn-secondary text-sm py-2">View public profile</Link>
              <Link href="/feed" className="btn-secondary text-sm py-2">Go to feed</Link>
              <Link href="/workspace" className="btn-primary text-sm py-2 flex items-center gap-1.5">
                <FolderLock className="w-4 h-4" /> FileManager workspace
              </Link>
            </div>
          </div>

          <div className="flex flex-wrap gap-2 mt-6 border-t border-primary-50 pt-4">
            {TABS.map((item) => (
              <button
                key={item.id}
                onClick={() => setTab(item.id)}
                className={`flex items-center gap-2 text-sm font-medium px-4 py-2 rounded-lg transition-colors ${
                  tab === item.id ? 'bg-primary-800 text-white' : 'text-primary-600 hover:bg-primary-50'
                }`}
              >
                <item.icon className="w-4 h-4" /> {item.label}
              </button>
            ))}
          </div>
        </div>

        {error && <div className="bg-red-50 border border-red-100 text-red-700 text-sm rounded-lg p-3 mb-4">{error}</div>}

        {tab === 'posts' && (
          <div className="space-y-5">
            <form onSubmit={publish} className="bg-white rounded-xl border border-primary-100 p-5">
              <h2 className="font-semibold text-primary-900 mb-3">Publish a legal note</h2>
              <div className="space-y-3">
                <input
                  value={composer.title}
                  onChange={(e) => setComposer({ ...composer, title: e.target.value })}
                  placeholder="Title (optional)"
                  className={field}
                />
                <textarea
                  value={composer.body}
                  onChange={(e) => setComposer({ ...composer, body: e.target.value })}
                  rows={4}
                  placeholder="A ruling, a contract clause, a procedural point, a question for colleagues…"
                  className={field}
                />
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    value={composer.category}
                    onChange={(e) => setComposer({ ...composer, category: e.target.value })}
                    className="text-xs border border-primary-200 rounded-lg px-2 py-1.5 text-primary-700"
                  >
                    {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                  </select>
                  <span className="text-xs text-primary-400 flex-1">Only legal content is published on Ostade.</span>
                  <button type="submit" disabled={publishing} className="btn-primary text-sm py-2 px-4 flex items-center gap-2 disabled:opacity-60">
                    {publishing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />} Publish
                  </button>
                </div>
              </div>
            </form>

            {postsLoading ? (
              <div className="flex items-center justify-center py-12 text-primary-400">
                <Loader2 className="w-5 h-5 animate-spin mr-2" /> Loading your posts…
              </div>
            ) : posts.length === 0 ? (
              <div className="bg-white rounded-xl border border-primary-100 p-10 text-center">
                <Newspaper className="w-8 h-8 text-primary-200 mx-auto mb-2" />
                <p className="text-primary-700 font-medium">You have not published anything yet</p>
                <p className="text-sm text-primary-400 mt-1">Your first note builds your public profile.</p>
              </div>
            ) : (
              <div className="space-y-4">
                {posts.map((post) => (
                  <PostCard key={post.id} post={post} currentUser={user} onDeleted={(id) => setPosts((prev) => prev.filter((p) => p.id !== id))} />
                ))}
              </div>
            )}
          </div>
        )}

        {tab === 'workspace' && (
          <div className="bg-white rounded-xl border border-primary-100 p-10 text-center">
            <FolderLock className="w-8 h-8 text-accent-600 mx-auto mb-3" />
            <p className="text-primary-900 font-semibold">Your FileManager has its own workspace page</p>
            <p className="text-sm text-primary-500 mt-1">Convert, merge, split, compress and OCR your documents with full-width room to work.</p>
            <Link href="/workspace" className="btn-primary text-sm py-2.5 px-5 mt-4 inline-flex items-center gap-2">
              Open the FileManager workspace <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        )}

        {tab === 'profile' && (
          <form onSubmit={saveProfile} className="bg-white rounded-xl border border-primary-100 p-6 space-y-4">
            <div>
              <h2 className="font-semibold text-primary-900">Public profile</h2>
              <p className="text-xs text-primary-400 mt-1">This is what colleagues see in the directory and on your page.</p>
            </div>

            {profile ? (
              <>
                <div className="grid sm:grid-cols-2 gap-4">
                  <label className="text-xs font-medium text-primary-700">
                    Full name
                    <input value={profile.full_name} onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} className={`mt-1 ${field}`} />
                  </label>
                  <label className="text-xs font-medium text-primary-700">
                    Headline
                    <input value={profile.headline} onChange={(e) => setProfile({ ...profile, headline: e.target.value })} className={`mt-1 ${field}`} placeholder="Family law & mediation" />
                  </label>
                </div>

                <label className="block text-xs font-medium text-primary-700">
                  About your practice
                  <textarea value={profile.bio} onChange={(e) => setProfile({ ...profile, bio: e.target.value })} rows={4} className={`mt-1 ${field}`} placeholder="Bar admissions, courts you appear before, languages, notable practice…" />
                </label>

                <div className="grid sm:grid-cols-3 gap-4">
                  <label className="text-xs font-medium text-primary-700">
                    Bar number
                    <input value={profile.bar_number} onChange={(e) => setProfile({ ...profile, bar_number: e.target.value })} className={`mt-1 ${field}`} />
                  </label>
                  <label className="text-xs font-medium text-primary-700">
                    Jurisdiction
                    <select value={profile.jurisdiction} onChange={(e) => setProfile({ ...profile, jurisdiction: e.target.value })} className={`mt-1 ${field}`}>
                      <option value="">Not set</option>
                      {JURISDICTIONS.map((j) => <option key={j} value={j}>{j}</option>)}
                    </select>
                  </label>
                  <label className="text-xs font-medium text-primary-700">
                    City
                    <input value={profile.location} onChange={(e) => setProfile({ ...profile, location: e.target.value })} className={`mt-1 ${field}`} />
                  </label>
                </div>

                <label className="block text-xs font-medium text-primary-700">
                  Practice areas / specialties
                  <input value={profile.practice_areas} onChange={(e) => setProfile({ ...profile, practice_areas: e.target.value })} className={`mt-1 ${field}`} placeholder="Family law, Contracts, Criminal defence" />
                </label>

                <div className="border-t border-primary-50 pt-4 grid sm:grid-cols-2 gap-4">
                  <label className="text-xs font-medium text-primary-700">
                      Firm / cabinet name
                      <input value={profile.firm_name} onChange={(e) => setProfile({ ...profile, firm_name: e.target.value })} className={`mt-1 ${field}`} placeholder="Cabinet Benali" />
                  </label>
                  <label className="text-xs font-medium text-primary-700">
                      Languages
                      <input value={profile.languages} onChange={(e) => setProfile({ ...profile, languages: e.target.value })} className={`mt-1 ${field}`} placeholder="Arabic, French, English" />
                  </label>
                  <label className="text-xs font-medium text-primary-700">
                      Years of experience
                      <input
                        type="number"
                        min="0"
                        max="70"
                        value={profile.years_experience}
                        onChange={(e) => setProfile({ ...profile, years_experience: e.target.value === '' ? '' : Number(e.target.value) })}
                        className={`mt-1 ${field}`}
                        placeholder="12"
                      />
                  </label>
                  <label className="text-xs font-medium text-primary-700">
                      Website
                      <input value={profile.website} onChange={(e) => setProfile({ ...profile, website: e.target.value })} className={`mt-1 ${field}`} placeholder="https://yourfirm.com" />
                  </label>
                </div>

                <div className="flex items-center gap-3">
                  <button type="submit" disabled={savingProfile} className="btn-primary text-sm py-2.5 px-5 flex items-center gap-2 disabled:opacity-60">
                    {savingProfile ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />} Save profile
                  </button>
                  {savedProfile && <span className="text-sm text-emerald-700 flex items-center gap-1"><Check className="w-4 h-4" /> Saved</span>}
                </div>
              </>
            ) : (
              <div className="flex items-center text-primary-400 text-sm"><Loader2 className="w-4 h-4 animate-spin mr-2" /> Loading profile…</div>
            )}
          </form>
        )}
      </div>
    </div>
  )
}
