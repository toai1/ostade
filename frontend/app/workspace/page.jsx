'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { Loader2, FolderLock, Newspaper, Info, CalendarDays } from 'lucide-react'
import { api, getStoredUser, getToken } from '@/lib/api'
import { initials, avatarColor } from '@/lib/ui'
import FileManager from '@/components/FileManager'

export default function WorkspacePage() {
  const router = useRouter()
  const [user, setUser] = useState(null)
  const [postCount, setPostCount] = useState(null)
  const [stats, setStats] = useState(null)

  useEffect(() => {
    if (!getToken()) {
      router.replace('/login')
      return
    }
    const current = getStoredUser()
    setUser(current)
    api(`/api/feed?username=${current?.username}`).then((d) => setPostCount(d.posts.length)).catch(() => {})
    api('/api/users/usage').then(setStats).catch(() => {})
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  if (!user) {
    return (
      <div className="min-h-screen flex items-center justify-center text-primary-400">
        <Loader2 className="w-5 h-5 animate-spin mr-2" /> Opening your workspace…
      </div>
    )
  }

  const planLabel = !stats
    ? '—'
    : stats.plan === 'free'
      ? 'Free'
      : stats.plan === 'pro'
        ? 'Pro'
        : stats.plan === 'enterprise'
          ? 'Enterprise'
          : stats.plan

  return (
    <div className="bg-gradient-hero min-h-screen py-8">
      <div className="container mx-auto px-4 max-w-6xl">

        <div className="bg-white rounded-2xl border border-primary-100 p-6 mb-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <span className={`w-14 h-14 rounded-2xl ${avatarColor(user.username)} text-white text-lg font-semibold flex items-center justify-center`}>
                {initials(user.full_name)}
              </span>
              <div>
                <div className="flex items-center gap-2">
                  <FolderLock className="w-5 h-5 text-accent-600" />
                  <h1 className="text-2xl font-serif font-bold text-primary-900">Your FileManager</h1>
                </div>
                <p className="text-sm text-primary-500 mt-0.5">
                  <span data-no-translate>{user.full_name}</span> · files never leave this device, stored in a private folder tied to your account
                </p>
              </div>
            </div>
            <div className="flex gap-2">
              <Link href={`/lawyers?u=${user.username}`} className="btn-secondary text-sm py-2">Profile</Link>
              <Link href="/schedule" className="btn-secondary text-sm py-2 inline-flex items-center gap-2">
                <CalendarDays className="w-4 h-4" /> Case schedule
              </Link>
              <Link href="/feed" className="btn-primary text-sm py-2">Go to feed</Link>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-6">
          {[
            { label: 'Legal posts', value: postCount ?? '—', href: '/feed', hint: 'published on the feed' },
            { label: 'Plan', value: planLabel, href: '/billing', hint: 'current subscription' },
            { label: 'Conversions today', value: stats ? `${stats.daily_conversions ?? 0}` : '—', hint: 'file tool usage' },
            { label: 'OCR pages', value: stats ? `${stats.ocr_pages_month ?? 0}` : '—', hint: 'recognised text pages' },
          ].map((stat) => (
            <div key={stat.label} className={`bg-white rounded-xl border border-primary-100 p-4 ${stat.href ? 'cursor-pointer hover:border-accent-300 transition-colors' : ''}`}
              onClick={stat.href ? () => window.location.assign(stat.href) : undefined}>
              <p className="text-lg font-semibold text-primary-900">{stat.value}</p>
              <p className="text-[11px] uppercase tracking-wide text-primary-400">{stat.label}</p>
              <p className="text-[10px] text-primary-300 mt-1">{stat.hint}</p>
            </div>
          ))}
        </div>

        <FileManager />

        <div className="mt-6 bg-white rounded-xl border border-primary-100 p-4 flex items-start gap-3">
          <Info className="w-4 h-4 text-primary-300 mt-0.5 shrink-0" />
          <p className="text-xs text-primary-500 leading-relaxed">
            The FileManager is per-lawyer and local-first: converted documents are saved under
            <span className="text-primary-800 font-medium"> backend/data</span> in a folder for your account only, and are
            never uploaded to Ostade. Only you can download your files. Publish legal notes from
            <Link href="/feed" className="text-primary-700 font-medium hover:underline"> the feed</Link>.
          </p>
        </div>
      </div>
    </div>
  )
}
