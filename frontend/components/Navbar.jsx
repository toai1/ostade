'use client'

import { useEffect, useRef, useState, useCallback } from 'react'
import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import {
  Menu,
  X,
  Scale,
  LogOut,
  LayoutDashboard,
  MessageCircle,
  Sparkles,
  Rss,
  Users,
  CalendarDays,
  FolderOpen,
  CreditCard,
  Globe,
  Download,
  Search,
  ChevronDown,
  Briefcase,
  UserRound,
  Building2,
  ReceiptText,
  FileSignature,
  BadgeCheck,
} from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import { api, clearSession, getStoredUser, getToken } from '@/lib/api'
import { initials, avatarColor } from '@/lib/ui'
import ScheduleAlerts from '@/components/ScheduleAlerts'
import LanguageSwitcher from '@/components/LanguageSwitcher'

const NAV_ICONS = {
  '/ostade': Sparkles,
  '/feed': Rss,
  '/directory': Users,
  '/messages': MessageCircle,
  '/schedule': CalendarDays,
  '/workspace': FolderOpen,
  '/billing': CreditCard,
  '/about': Globe,
  '/download': Download,
  '/practice': LayoutDashboard,
  '/matters': Briefcase,
  '/clients': UserRound,
  '/firm': Building2,
  '/invoices': ReceiptText,
  '/signatures': FileSignature,
  '/verification': BadgeCheck,
  '/search': Search,
}

// The five destinations members open most often. They sit as an icon strip in
// the top bar so they are one click away from every page, on any screen wide
// enough for the desktop navigation.
const QUICK_LINKS = [
  { href: '/ostade', label: 'Ostade', icon: Sparkles, accent: true },
  { href: '/feed', label: 'Feed', icon: Rss },
  { href: '/schedule', label: 'Schedule', icon: CalendarDays, staffOnly: true },
  { href: '/workspace', label: 'Workspace', icon: FolderOpen, staffOnly: true },
  { href: '/messages', label: 'Messages', icon: MessageCircle, badge: true },
]

const PRACTICE_LINKS = [
  { href: '/practice', label: 'Practice overview', icon: LayoutDashboard },
  { href: '/matters', label: 'Matters', icon: Briefcase },
  { href: '/clients', label: 'Clients & intake', icon: UserRound },
  { href: '/firm', label: 'Firm & team', icon: Building2 },
  { href: '/invoices', label: 'Invoices', icon: ReceiptText },
  { href: '/signatures', label: 'Signatures', icon: FileSignature },
  { href: '/verification', label: 'Bar verification', icon: BadgeCheck },
]

export default function Navbar() {
  const pathname = usePathname()
  const router = useRouter()
  const [isOpen, setIsOpen] = useState(false)
  const [scrolled, setScrolled] = useState(false)
  const [user, setUser] = useState(null)
  const [unread, setUnread] = useState(0)
  const isGuest = user?.role === 'guest'
  const [practiceOpen, setPracticeOpen] = useState(false)
  const practiceRef = useRef(null)

  useEffect(() => {
    const sync = () => setUser(getToken() ? getStoredUser() : null)
    sync()
    window.addEventListener('mizan-session', sync)
    window.addEventListener('storage', sync)
    const handleScroll = () => setScrolled(window.scrollY > 12)
    handleScroll()
    window.addEventListener('scroll', handleScroll, { passive: true })
    return () => {
      window.removeEventListener('mizan-session', sync)
      window.removeEventListener('storage', sync)
      window.removeEventListener('scroll', handleScroll)
    }
  }, [pathname])

  useEffect(() => {
    setPracticeOpen(false)
  }, [pathname])

  useEffect(() => {
    if (!practiceOpen) return undefined
    const onDown = (event) => {
      if (practiceRef.current && !practiceRef.current.contains(event.target)) {
        setPracticeOpen(false)
      }
    }
    document.addEventListener('mousedown', onDown)
    return () => document.removeEventListener('mousedown', onDown)
  }, [practiceOpen])

  const pollUnread = useCallback(() => {
    if (!getToken()) return
    api('/api/messages/unread-count').then((d) => setUnread(d.unread || 0)).catch(() => {})
  }, [])

  useEffect(() => {
    pollUnread()
    const tick = () => {
      if (!document.hidden) pollUnread()
    }
    const interval = setInterval(tick, 30000)
    const onVisible = () => {
      if (!document.hidden) pollUnread()
    }
    document.addEventListener('visibilitychange', onVisible)
    return () => {
      clearInterval(interval)
      document.removeEventListener('visibilitychange', onVisible)
    }
  }, [pollUnread, pathname, user?.id])

  const links = [
    { href: '/ostade', label: 'Ostade', accent: true },
    { href: '/feed', label: 'Feed' },
    { href: '/directory', label: 'Find a colleague' },
    { href: '/messages', label: 'Messages', badge: unread },
  ]
  if (!isGuest) {
    links.push({ href: '/schedule', label: 'Schedule' })
    links.push({ href: '/workspace', label: 'Workspace' })
    links.push({ href: '/billing', label: 'Billing' })
  }
  links.push({ href: '/about', label: 'About' })
  links.push({ href: '/download', label: 'Download' })

  const signOut = () => {
    clearSession()
    setUser(null)
    setUnread(0)
    window.dispatchEvent(new Event('mizan-session'))
    router.push('/login')
  }

  const isActive = (href) => pathname === href || pathname.startsWith(`${href}/`)
  const practiceActive = PRACTICE_LINKS.some((item) => isActive(item.href))
  const searchActive = isActive('/search')

  const desktopLinkClass = (item) => {
    const active = isActive(item.href)
    if (item.accent) {
      return `relative inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-[13px] font-semibold transition-all duration-200 ${
        active
          ? 'bg-gradient-to-r from-accent-300 to-accent-400 text-primary-950 shadow-md shadow-accent-600/20 ring-1 ring-accent-500/30'
          : 'text-accent-800 hover:text-accent-900 hover:bg-white/70'
      }`
    }
    return `relative inline-flex items-center rounded-xl px-3 py-2 text-[13px] font-medium transition-all duration-200 ${
      active
        ? 'bg-white text-primary-900 shadow-sm ring-1 ring-primary-200/70'
        : 'text-primary-600 hover:text-primary-900 hover:bg-white/60'
    }`
  }

  return (
    <nav
      className={`sticky top-0 z-50 transition-all duration-300 ${
        scrolled
          ? 'bg-white/85 backdrop-blur-xl border-b border-primary-100/70 shadow-[0_12px_32px_-26px_rgba(12,21,36,0.6)]'
          : 'bg-white/95 border-b border-primary-100/60'
      }`}
    >
      <div className="container mx-auto px-4">
        <div className="flex h-16 items-center justify-between gap-3">
          {/* Brand */}
          <Link href="/" className="group flex shrink-0 items-center gap-2.5">
            <motion.div whileHover={{ scale: 1.05, rotate: -4 }} whileTap={{ scale: 0.95 }} className="relative">
              <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-primary-900 to-primary-800 shadow-lg shadow-primary-950/20 ring-1 ring-primary-950/5">
                <Scale className="h-[19px] w-[19px] text-accent-300" strokeWidth={2.2} />
              </div>
              <div className="leading-none">
                <span className="block font-serif text-[21px] font-bold tracking-tight text-primary-950">
                  Ostade
                </span>
                <span className="mt-1 block text-[9px] font-semibold uppercase tracking-[0.22em] text-accent-600">
                  for lawyers
                </span>
              </div>
            </motion.div>
          </Link>

          {/* Quick access icons */}
          {user ? (
            <div className="hidden items-center gap-0.5 rounded-2xl border border-primary-100/80 bg-primary-50/70 p-1 shadow-[inset_0_1px_2px_rgba(15,23,42,0.04)] lg:flex">
              {QUICK_LINKS.filter((item) => !(item.staffOnly && isGuest)).map((item) => {
                const Icon = item.icon
                const active = isActive(item.href)
                const badge = item.badge ? unread : 0
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    aria-label={item.label}
                    aria-current={active ? 'page' : undefined}
                    title={item.label}
                    className={`relative inline-flex h-9 w-9 items-center justify-center rounded-xl transition-all duration-200 ${
                      active
                        ? item.accent
                          ? 'bg-gradient-to-r from-accent-300 to-accent-400 text-primary-950 shadow-md shadow-accent-600/20 ring-1 ring-accent-500/30'
                          : 'bg-white text-primary-900 shadow-sm ring-1 ring-primary-200/70'
                        : item.accent
                          ? 'text-accent-800 hover:bg-white/70 hover:text-accent-900'
                          : 'text-primary-500 hover:bg-white/70 hover:text-primary-900'
                    }`}
                  >
                    <Icon className="h-4 w-4" strokeWidth={2} />
                    {badge > 0 && (
                      <span className="absolute -top-1 -end-1 flex h-[17px] min-w-[17px] items-center justify-center rounded-full bg-accent-500 px-1 text-[10px] font-bold text-primary-950 ring-2 ring-white">
                        {badge > 9 ? '9+' : badge}
                      </span>
                    )}
                  </Link>
                )
              })}
            </div>
          ) : null}

          {/* Desktop navigation */}
          <div className="mx-auto hidden items-center gap-0.5 rounded-2xl border border-primary-100/80 bg-primary-50/70 p-1 shadow-[inset_0_1px_2px_rgba(15,23,42,0.04)] xl:flex">
            {!isGuest && (
              <div className="relative" ref={practiceRef}>
                <button
                  type="button"
                  onClick={() => setPracticeOpen((value) => !value)}
                  aria-expanded={practiceOpen}
                  aria-haspopup="menu"
                  className={`relative inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-[13px] font-medium transition-all duration-200 ${
                    practiceActive || practiceOpen
                      ? 'bg-white text-primary-900 shadow-sm ring-1 ring-primary-200/70'
                      : 'text-primary-600 hover:text-primary-900 hover:bg-white/60'
                  }`}
                >
                  <Briefcase className="h-3.5 w-3.5" />
                  <span className="whitespace-nowrap">Practice</span>
                  <ChevronDown className={`h-3.5 w-3.5 transition-transform ${practiceOpen ? 'rotate-180' : ''}`} />
                </button>
                <AnimatePresence>
                  {practiceOpen && (
                    <motion.div
                      initial={{ opacity: 0, y: -6, scale: 0.98 }}
                      animate={{ opacity: 1, y: 0, scale: 1 }}
                      exit={{ opacity: 0, y: -6, scale: 0.98 }}
                      transition={{ duration: 0.15 }}
                      role="menu"
                      className="absolute start-0 top-full z-50 mt-2 w-60 rounded-2xl border border-primary-100 bg-white p-1.5 shadow-xl shadow-primary-950/10"
                    >
                      {PRACTICE_LINKS.map((item) => {
                        const active = isActive(item.href)
                        return (
                          <Link
                            key={item.href}
                            href={item.href}
                            onClick={() => setPracticeOpen(false)}
                            role="menuitem"
                            className={`flex items-center gap-2.5 rounded-xl px-2.5 py-2 text-[13px] font-medium transition-colors ${
                              active ? 'bg-primary-50 text-primary-900' : 'text-primary-600 hover:bg-primary-50 hover:text-primary-900'
                            }`}
                          >
                            <span className={`flex h-7 w-7 items-center justify-center rounded-lg ${active ? 'bg-primary-800 text-accent-300' : 'bg-primary-50 text-primary-500'}`}>
                              <item.icon className="h-3.5 w-3.5" />
                            </span>
                            <span className="flex-1 whitespace-nowrap">{item.label}</span>
                            {active ? <span className="h-1.5 w-1.5 rounded-full bg-primary-400" /> : null}
                          </Link>
                        )
                      })}
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            )}
            {links.filter((item) => !QUICK_LINKS.some((quick) => quick.href === item.href)).map((item) => (
              <Link
                key={item.href}
                href={item.href}
                aria-current={isActive(item.href) ? 'page' : undefined}
                className={desktopLinkClass(item)}
              >
                {item.accent ? <Sparkles className="h-3.5 w-3.5" /> : null}
                <span className="whitespace-nowrap">{item.label}</span>
                {item.badge > 0 && (
                  <span className="absolute -top-1 -end-1 flex h-[17px] min-w-[17px] items-center justify-center rounded-full bg-accent-500 px-1 text-[10px] font-bold text-primary-950 ring-2 ring-white">
                    {item.badge > 9 ? '9+' : item.badge}
                  </span>
                )}
              </Link>
            ))}
            {!isGuest && (
              <Link
                href="/search"
                aria-label="Search"
                title="Search matters, clients and colleagues"
                className={`relative inline-flex items-center justify-center rounded-xl p-2 transition-all duration-200 ${
                  searchActive
                    ? 'bg-white text-primary-900 shadow-sm ring-1 ring-primary-200/70'
                    : 'text-primary-500 hover:text-primary-900 hover:bg-white/60'
                }`}
              >
                <Search className="h-4 w-4" />
              </Link>
            )}
          </div>

          {/* Account actions */}
          <div className="flex shrink-0 items-center gap-1.5">
            <div className="hidden items-center gap-1.5 sm:flex">
              <LanguageSwitcher compact className="xl:hidden" />
              <LanguageSwitcher className="hidden xl:inline-flex" />
              <ScheduleAlerts />
            </div>

            {user ? (
              < >
                {isGuest && (
                  <span className="hidden rounded-full border border-primary-100 bg-primary-50 px-2 py-1 text-[9px] font-semibold uppercase tracking-[0.14em] text-primary-500 xl:inline-flex">
                    Guest
                  </span>
                )}{isGuest && (
                  <span className="mx-1 hidden h-6 w-px bg-primary-100 xl:block" />
                )}
                <Link
                  href={isGuest ? '/messages' : `/lawyers?u=${user.username}`}
                  className="group flex items-center gap-2 rounded-full p-1 transition-colors hover:bg-primary-50 xl:pe-3"
                >
                  <span
                    className={`flex h-9 w-9 items-center justify-center rounded-full text-xs font-semibold text-white shadow-sm ring-2 ring-white ${isGuest ? 'bg-primary-400' : avatarColor(user.username)}`}
                  >
                    {isGuest ? 'G' : initials(user.full_name)}
                  </span>
                  <span
                    data-no-translate
                    className="hidden max-w-[130px] truncate text-sm font-semibold text-primary-800 xl:block"
                  >
                    {user.full_name}
                  </span>
                </Link>
                <button onClick={signOut} title="Sign out" className="rounded-xl p-2.5 text-primary-400 transition-colors hover:bg-rose-50 hover:text-rose-600">
                  <LogOut className="h-4 w-4" />
                </button>
              </>
            ) : (
              <div className="ms-1 flex items-center gap-2">
                <Link href="/login" className="btn-ghost text-sm py-2">Sign in</Link>
                <Link href="/register" className="btn-primary text-sm py-2 flex items-center gap-2">
                  <LayoutDashboard className="w-4 h-4" /> Join Ostade
                </Link>
              </div>
            )}

            <motion.button
              className="relative rounded-xl p-2 text-primary-700 transition-colors hover:bg-primary-50 xl:hidden"
              onClick={() => setIsOpen(!isOpen)}
              whileTap={{ scale: 0.9 }}
              aria-label="Menu"
              aria-expanded={isOpen}
            >
              {isOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
              {unread > 0 && !isOpen && (
                <span className="absolute end-1.5 top-1.5 h-2 w-2 rounded-full bg-accent-500 ring-2 ring-white" />
              )}
            </motion.button>
          </div>
        </div>

        <AnimatePresence>
          {isOpen && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.25 }}
              className="overflow-hidden xl:hidden"
            >
              <div className="flex flex-col gap-1 border-t border-primary-100 py-4">
                <div className="flex items-center justify-between gap-2 px-1 pb-3">
                  <LanguageSwitcher />
                  <ScheduleAlerts />
                </div>
                {links.map((item) => {
                  const Icon = NAV_ICONS[item.href]
                  const active = isActive(item.href)
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setIsOpen(false)}
                      className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors ${
                        item.accent
                          ? 'bg-gradient-to-r from-accent-100 to-accent-50 text-accent-900'
                          : active
                            ? 'bg-primary-50 text-primary-900'
                            : 'text-primary-700 hover:bg-primary-50'
                      }`}
                    >
                      {Icon ? (
                        <Icon
                          className={`h-4 w-4 ${item.accent ? 'text-accent-600' : 'text-primary-400'}`}
                          strokeWidth={2}
                        />
                      ) : null}
                      <span className="whitespace-nowrap">{item.label}</span>
                      {item.badge > 0 && (
                        <span className="ms-auto flex h-5 min-w-[20px] items-center justify-center rounded-full bg-accent-500 px-1.5 text-[10px] font-bold text-primary-950">
                          {item.badge > 9 ? '9+' : item.badge}
                        </span>
                      )}
                      {active && !item.accent ? (
                        <span className="ms-auto h-1.5 w-1.5 rounded-full bg-primary-400" />
                      ) : null}
                    </Link>
                  )
                })}

                {!isGuest && (
                  <>
                    <Link
                      href="/search"
                      onClick={() => setIsOpen(false)}
                      className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors ${
                        searchActive ? 'bg-primary-50 text-primary-900' : 'text-primary-700 hover:bg-primary-50'
                      }`}
                    >
                      <Search className="h-4 w-4 text-primary-400" strokeWidth={2} />
                      <span className="whitespace-nowrap">Search</span>
                    </Link>

                    <div className="mt-1 border-t border-primary-100 pt-2">
                      <p className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-[0.16em] text-primary-400">
                        Practice
                      </p>
                      <div className="grid grid-cols-2 gap-1">
                        {PRACTICE_LINKS.map((item) => {
                          const Icon = item.icon
                          const active = isActive(item.href)
                          return (
                            <Link
                              key={item.href}
                              href={item.href}
                              onClick={() => setIsOpen(false)}
                              className={`flex items-center gap-2 rounded-xl px-2.5 py-2 text-xs font-medium transition-colors ${
                                active ? 'bg-primary-50 text-primary-900' : 'text-primary-700 hover:bg-primary-50'
                              }`}
                            >
                              <Icon className={`h-3.5 w-3.5 ${active ? 'text-primary-700' : 'text-primary-400'}`} strokeWidth={2} />
                              <span className="truncate">{item.label}</span>
                            </Link>
                          )
                        })}
                      </div>
                    </div>
                  </>
                )}

                <div className="mt-2 border-t border-primary-100 pt-3">
                  {user ? (
                    < >
                      {isGuest && (
                        <span className="mx-1 mb-2 inline-flex rounded-full border border-primary-100 bg-primary-50 px-2 py-1 text-[10px] font-semibold uppercase tracking-wide text-primary-500">
                          Guest account
                        </span>
                      )}
                      {isGuest && (
                        <Link
                          href={`/messages?u=${user.username}`}
                          onClick={() => setIsOpen(false)}
                          className="flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-primary-700 transition-colors hover:bg-primary-50"
                        >
                          <MessageCircle className="h-4 w-4 text-primary-400" /> My messages
                        </Link>
                      )}
                      <button onClick={signOut} className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium text-primary-700 transition-colors hover:bg-rose-50 hover:text-rose-600">
                        <LogOut className="h-4 w-4" /> Sign out
                      </button>
                    </>
                  ) : (
                    <div className="mt-1 flex flex-col gap-2 px-1">
                      <Link href="/login" className="btn-secondary text-center" onClick={() => setIsOpen(false)}>
                        Sign in
                      </Link>
                      <Link href="/register" className="btn-primary text-center" onClick={() => setIsOpen(false)}>
                        Join Ostade
                      </Link>
                    </div>
                  )}
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </nav>
  )
}