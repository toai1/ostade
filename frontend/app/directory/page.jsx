'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { Loader2, Search, MapPin, Scale, BadgeCheck } from 'lucide-react'
import { api, getToken } from '@/lib/api'
import { initials, avatarColor } from '@/lib/ui'

export default function Directory() {
  const router = useRouter()
  const [lawyers, setLawyers] = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    if (!getToken()) {
      router.replace('/login')
      return
    }
    load('')
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const load = async (q) => {
    setLoading(true)
    setError('')
    try {
      const params = new URLSearchParams()
      if (q) params.set('q', q)
      const data = await api(`/api/lawyers?${params.toString()}`)
      setLawyers(data.lawyers)
    } catch (err) {
      if (err.status === 401) router.replace('/login')
      else setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const submit = (e) => {
    e.preventDefault()
    load(search.trim())
  }

  return (
    <div className="bg-gradient-hero min-h-screen py-10">
      <div className="container mx-auto px-4">
        <div className="max-w-3xl mb-8">
          <h1 className="text-3xl font-serif font-bold text-primary-900 mb-2">Find a colleague</h1>
          <p className="text-primary-500 text-sm">
            Every member of Ostade is a licensed lawyer. Search by name, practice area, city or jurisdiction.
          </p>
        </div>

        <form onSubmit={submit} className="flex gap-2 mb-8 max-w-xl">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-primary-300" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Family law, Algiers, Amina…"
              className="w-full pl-9 pr-3 py-3 text-sm bg-white border border-primary-100 rounded-lg focus:ring-2 focus:ring-primary-600 outline-none"
            />
          </div>
          <button type="submit" className="btn-primary text-sm px-5">Search</button>
        </form>

        {error && <div className="bg-red-50 border border-red-100 text-red-700 text-sm rounded-lg p-3 mb-4">{error}</div>}

        {loading ? (
          <div className="flex items-center justify-center py-16 text-primary-400">
            <Loader2 className="w-5 h-5 animate-spin mr-2" /> Loading lawyers…
          </div>
        ) : lawyers.length === 0 ? (
          <div className="bg-white rounded-xl border border-primary-100 p-12 text-center">
            <Scale className="w-8 h-8 text-primary-200 mx-auto mb-3" />
            <p className="text-primary-700 font-medium">No lawyers match that search</p>
            <p className="text-sm text-primary-400 mt-1">Try a practice area or a city instead.</p>
          </div>
        ) : (
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {lawyers.map((lawyer) => (
              <Link
                key={lawyer.username}
                href={`/lawyers?u=${lawyer.username}`}
                className="bg-white rounded-xl border border-primary-100 p-5 hover:border-accent-300 hover:shadow-lg transition-all"
              >
                <div className="flex items-start gap-3">
                  <span className={`w-12 h-12 rounded-full ${avatarColor(lawyer.username)} text-white font-semibold flex items-center justify-center shrink-0`}>
                    {initials(lawyer.full_name)}
                  </span>
                  <div className="min-w-0">
                    <p className="font-semibold text-primary-900 truncate">{lawyer.full_name}</p>
                    <p className="text-xs text-primary-500 truncate">{lawyer.headline}</p>
                    <p className="text-[11px] text-primary-400 mt-1 flex items-center gap-1 truncate">
                      <BadgeCheck className="w-3 h-3 text-accent-600" />
                      {lawyer.jurisdiction || 'Jurisdiction not set'}
                      {lawyer.bar_number ? ` · Bar ${lawyer.bar_number}` : ''}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap gap-1.5 mt-3">
                  {lawyer.practice_areas.slice(0, 3).map((area) => (
                    <span key={area} className="text-[11px] bg-primary-50 text-primary-700 px-2 py-0.5 rounded-full">{area}</span>
                  ))}
                  {lawyer.practice_areas.length === 0 && <span className="text-[11px] text-primary-300">Practice areas not set</span>}
                </div>

                <div className="flex items-center justify-between mt-4 text-xs text-primary-400">
                  <span className="flex items-center gap-1"><MapPin className="w-3 h-3" /> {lawyer.location || '—'}</span>
                  <span>{lawyer.post_count} {lawyer.post_count === 1 ? 'post' : 'posts'}</span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
