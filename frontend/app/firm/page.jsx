'use client'

import { useCallback, useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import {
  Briefcase,
  Building2,
  Check,
  ClipboardList,
  Copy,
  Crown,
  Loader2,
  Mail,
  Plus,
  RefreshCw,
  ShieldCheck,
  Trash2,
  UserPlus,
  Users,
  Wallet,
} from 'lucide-react'
import { api, getStoredUser, getToken } from '@/lib/api'
import { useI18n } from '@/lib/i18n'
import { localeFor } from '@/lib/locale'
import { copyText, dateLabel, money, readParam, titleCase } from '@/lib/practice'
import { CopyButton, Empty, Field, INPUT, Notice, Section, SELECT, Spinner, Tabs, TEXTAREA } from '@/components/practice/PracticeUI'

const ROLES = [
  { id: 'admin', label: 'Admin' },
  { id: 'lawyer', label: 'Lawyer' },
  { id: 'paralegal', label: 'Paralegal' },
  { id: 'assistant', label: 'Assistant' },
]

const ROLE_NOTE = {
  owner: 'Full control, one per firm',
  admin: 'Invite and manage members',
  lawyer: 'Write to matters and files',
  paralegal: 'Read files, add material',
  assistant: 'Read files, add material',
}

const EMPTY_FIRM = {
  name: '',
  city: '',
  address: '',
  phone: '',
  email: '',
  website: '',
  bar_association: '',
  description: '',
}

export default function FirmPage() {
  const router = useRouter()
  const { lang } = useI18n()
  const locale = localeFor(lang)

  const [user, setUser] = useState(null)
  const [booting, setBooting] = useState(true)
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [mode, setMode] = useState('create')
  const [createForm, setCreateForm] = useState(EMPTY_FIRM)
  const [joinCode, setJoinCode] = useState('')
  const [tab, setTab] = useState('members')
  const [invite, setInvite] = useState({ email: '', role: 'lawyer', title: '' })
  const [settings, setSettings] = useState(EMPTY_FIRM)
  const [busy, setBusy] = useState('')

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
    const code = readParam('join')
    if (code) {
      setMode('join')
      setJoinCode(code)
    }
    setBooting(false)
  }, [router])

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const result = await api('/api/firms/mine')
      setData(result)
      if (result.firm) {
        setSettings({
          name: result.firm.name || '',
          city: result.firm.city || '',
          address: result.firm.address || '',
          phone: result.firm.phone || '',
          email: result.firm.email || '',
          website: result.firm.website || '',
          bar_association: result.firm.bar_association || '',
          description: result.firm.description || '',
        })
      }
      setError('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (user) load()
  }, [user, load])

  const firm = data?.firm
  const members = data?.members || []
  const stats = data?.stats
  const myRole = firm?.my_role
  const canManage = ['owner', 'admin'].includes(myRole)

  const memberRoles = useMemo(
    () => members.filter((member) => member.status !== 'removed'),
    [members],
  )

  const createFirm = async (event) => {
    event.preventDefault()
    setError('')
    if (!createForm.name.trim()) {
      setError('Give the firm a name.')
      return
    }
    setBusy('create')
    try {
      await api('/api/firms', { method: 'POST', body: createForm })
      setNotice('Firm created. Invite your colleagues next.')
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const joinFirm = async (event) => {
    event.preventDefault()
    setError('')
    if (!joinCode.trim()) {
      setError('Enter the invite code.')
      return
    }
    setBusy('join')
    try {
      await api('/api/firms/join', { method: 'POST', body: { invite_code: joinCode.trim().toUpperCase() } })
      setNotice('You joined the firm. Its matters are now in your practice.')
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const sendInvite = async (event) => {
    event.preventDefault()
    setError('')
    if (!invite.email.trim() && !['assistant', 'paralegal'].includes(invite.role)) {
      setError('An email address is required for a lawyer or admin invitation.')
      return
    }
    setBusy('invite')
    try {
      const result = await api(`/api/firms/${firm.id}/invite`, {
        method: 'POST',
        body: { email: invite.email.trim(), role: invite.role, title: invite.title.trim() },
      })
      setNotice(
        result.member?.status === 'active'
          ? `${invite.email || 'Member'} added to the firm.`
          : `Invitation saved for ${invite.email}. Share the invite code with them.`,
      )
      setInvite({ email: '', role: 'lawyer', title: '' })
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const updateMember = async (member, patch) => {
    setBusy(`member-${member.id}`)
    setError('')
    try {
      await api(`/api/firms/${firm.id}/members/${member.id}`, { method: 'PUT', body: patch })
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const removeMember = async (member) => {
    if (!window.confirm(`Remove ${member.full_name || member.email} from the firm?`)) return
    setBusy(`remove-${member.id}`)
    setError('')
    try {
      await api(`/api/firms/${firm.id}/members/${member.id}`, { method: 'DELETE' })
      setNotice('Member removed.')
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const rotateCode = async () => {
    if (!window.confirm('Generate a new invite code? The old code stops working immediately.')) return
    setBusy('rotate')
    try {
      const result = await api(`/api/firms/${firm.id}/invite-code`, { method: 'POST' })
      setNotice('Invite code rotated.')
      await load()
      if (result?.invite_code) await copyText(result.invite_code)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const saveSettings = async (event) => {
    event.preventDefault()
    setError('')
    setBusy('settings')
    try {
      await api(`/api/firms/${firm.id}`, { method: 'PUT', body: settings })
      setNotice('Firm details saved.')
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  if (booting || !user) return <Spinner label="Opening the firm…" />

  const inviteLink = firm ? `${window.location.origin}/firm/?join=${firm.invite_code}` : ''

  return (
    <div className="min-h-screen bg-gradient-hero py-8">
      <div className="container mx-auto max-w-5xl px-4">
        <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="font-serif text-2xl font-bold text-primary-900">Firm &amp; team</h1>
            <p className="mt-0.5 text-sm text-primary-500">
              Share matters with your colleagues, assign roles and keep every file in one place.
            </p>
          </div>
          {firm ? (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-primary-200 bg-white px-3 py-1.5 text-[11px] font-semibold text-primary-600">
              <Crown className="h-3.5 w-3.5 text-accent-500" /> {titleCase(myRole || 'member')}
            </span>
          ) : null}
        </div>

        <Notice tone="error" onClose={() => setError('')}>{error}</Notice>
        <Notice tone="success" onClose={() => setNotice('')}>{notice}</Notice>

        {loading && !data ? (
          <Section><Spinner label="Loading the firm…" /></Section>
        ) : !firm ? (
          <div className="grid gap-4 lg:grid-cols-2">
            <Section
              title="Create a firm"
              subtitle="One workspace, every lawyer, one shared set of files."
              action={
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary-800 text-accent-400">
                  <Building2 className="h-4 w-4" />
                </span>
              }
            >
              <form onSubmit={createFirm} className="space-y-3">
                <Field label="Firm name">
                  <input value={createForm.name} onChange={(e) => setCreateForm({ ...createForm, name: e.target.value })} className={INPUT} placeholder="Benali & Associés" required />
                </Field>
                <div className="grid gap-3 sm:grid-cols-2">
                  <Field label="City">
                    <input value={createForm.city} onChange={(e) => setCreateForm({ ...createForm, city: e.target.value })} className={INPUT} placeholder="Alger" />
                  </Field>
                  <Field label="Bar association">
                    <input value={createForm.bar_association} onChange={(e) => setCreateForm({ ...createForm, bar_association: e.target.value })} className={INPUT} placeholder="Barreau d'Alger" />
                  </Field>
                  <Field label="Phone">
                    <input value={createForm.phone} onChange={(e) => setCreateForm({ ...createForm, phone: e.target.value })} className={INPUT} placeholder="+213…" />
                  </Field>
                  <Field label="Email">
                    <input type="email" value={createForm.email} onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })} className={INPUT} placeholder="contact@firm.dz" />
                  </Field>
                </div>
                <Field label="Description">
                  <textarea value={createForm.description} onChange={(e) => setCreateForm({ ...createForm, description: e.target.value })} className={TEXTAREA} placeholder="Practice areas, languages, how the team works…" />
                </Field>
                <button type="submit" disabled={busy === 'create'} className="btn-primary inline-flex w-full items-center justify-center gap-2 py-2 text-sm disabled:opacity-50">
                  {busy === 'create' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
                  Create the firm
                </button>
              </form>
            </Section>

            <Section
              title="Join an existing firm"
              subtitle="Use the invite code your firm’s owner gave you."
              action={
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary-50 text-primary-600">
                  <Users className="h-4 w-4" />
                </span>
              }
            >
              <form onSubmit={joinFirm} className="space-y-3">
                <Field label="Invite code" hint="Ten characters, for example A1B2C3D4E5.">
                  <input
                    value={joinCode}
                    onChange={(e) => setJoinCode(e.target.value.toUpperCase())}
                    className={`${INPUT} font-mono tracking-wider`}
                    placeholder="A1B2C3D4E5"
                    maxLength={24}
                  />
                </Field>
                <button type="submit" disabled={busy === 'join'} className="btn-secondary inline-flex w-full items-center justify-center gap-2 py-2 text-sm disabled:opacity-50">
                  {busy === 'join' ? <Loader2 className="h-4 w-4 animate-spin" /> : <UserPlus className="h-4 w-4" />}
                  Join the firm
                </button>
                <p className="rounded-xl bg-primary-50/60 p-3 text-[11px] text-primary-500">
                  Joining gives you access to the firm’s matters according to the role the owner assigns. You keep your
                  personal profile and your own subscriptions.
                </p>
              </form>
            </Section>
          </div>
        ) : (
          <>
            <div className="mb-4 rounded-2xl border border-primary-100 bg-white p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-primary-800 text-lg font-bold text-accent-400">
                    <Building2 className="h-6 w-6" />
                  </span>
                  <div>
                    <h2 className="font-serif text-xl font-bold text-primary-900" data-no-translate>{firm.name}</h2>
                    <p className="text-[11px] text-primary-500">
                      {firm.city || 'No city'}
                      {firm.bar_association ? ` · ${firm.bar_association}` : ''}
                      {firm.created_at ? ` · since ${dateLabel(firm.created_at, locale)}` : ''}
                    </p>
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <CopyButton value={inviteLink} label="Copy invite link" />
                  <Link href="/matters" className="btn-secondary inline-flex items-center gap-1.5 py-2 text-xs">
                    <Briefcase className="h-3.5 w-3.5" /> Firm matters
                  </Link>
                </div>
              </div>

              <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-4">
                {[
                  { label: 'Members', value: stats?.members ?? members.length, icon: Users },
                  { label: 'Matters', value: stats?.matters ?? 0, icon: Briefcase },
                  { label: 'Open files', value: stats?.open_matters ?? 0, icon: ClipboardList },
                  { label: 'Outstanding', value: money(stats?.outstanding || 0, stats?.currency || 'DZD'), icon: Wallet },
                ].map((stat) => (
                  <div key={stat.label} className="rounded-xl bg-primary-50/60 px-3 py-2">
                    <stat.icon className="h-3.5 w-3.5 text-primary-400" />
                    <p className="mt-1 truncate text-sm font-bold text-primary-900">{stat.value}</p>
                    <p className="text-[10px] uppercase tracking-wide text-primary-400">{stat.label}</p>
                  </div>
                ))}
              </div>

              {canManage ? (
                <div className="mt-3 flex flex-wrap items-center gap-2 rounded-xl border border-primary-100 bg-primary-50/40 px-3 py-2.5">
                  <span className="text-[10px] font-semibold uppercase tracking-wide text-primary-400">Invite code</span>
                  <code className="rounded-lg bg-white px-2 py-1 font-mono text-xs font-bold tracking-widest text-primary-900">{firm.invite_code}</code>
                  <CopyButton value={firm.invite_code} label="Copy code" />
                  <button
                    type="button"
                    onClick={rotateCode}
                    disabled={busy === 'rotate'}
                    className="inline-flex items-center gap-1 rounded-lg px-2 py-1.5 text-[11px] font-medium text-primary-500 hover:bg-white hover:text-primary-800 disabled:opacity-50"
                  >
                    {busy === 'rotate' ? <Loader2 className="h-3 w-3 animate-spin" /> : <RefreshCw className="h-3 w-3" />}
                    Rotate
                  </button>
                </div>
              ) : null}
            </div>

            <div className="mb-4 rounded-2xl border border-primary-100 bg-white p-3">
              <Tabs
                value={tab}
                onChange={setTab}
                items={[
                  { id: 'members', label: 'Members', icon: Users, count: memberRoles.length },
                  { id: 'invite', label: 'Invite', icon: UserPlus },
                  { id: 'settings', label: 'Settings', icon: ShieldCheck },
                ]}
              />
            </div>

            {tab === 'members' ? (
              <Section title="Team members" subtitle="Owner and admins can change roles and remove members.">
                {memberRoles.length === 0 ? (
                  <Empty icon={Users} title="No members yet" text="Invite a colleague using their email or the invite code." />
                ) : (
                  <div className="space-y-2">
                    {memberRoles.map((member) => (
                      <div key={member.id} className="flex flex-wrap items-center gap-2 rounded-xl border border-primary-100 px-3 py-2.5">
                        <span className={`flex h-9 w-9 items-center justify-center rounded-full text-xs font-bold text-white ${member.role === 'owner' ? 'bg-primary-800' : 'bg-primary-400'}`}>
                          {(member.full_name || member.email || '?').slice(0, 2).toUpperCase()}
                        </span>
                        <div className="min-w-0 flex-1">
                          <p className="flex flex-wrap items-center gap-1.5 text-xs font-semibold text-primary-900" data-no-translate>
                            {member.full_name || member.email}
                            {member.role === 'owner' ? <Crown className="h-3 w-3 text-accent-500" /> : null}
                            {member.is_verified ? <ShieldCheck className="h-3 w-3 text-emerald-500" /> : null}
                          </p>
                          <p className="truncate text-[10px] text-primary-400" data-no-translate>
                            {member.email || 'No email'}
                            {member.title ? ` · ${member.title}` : ''}
                            {' · '}{member.status}
                            {member.joined_at ? ` · joined ${dateLabel(member.joined_at, locale)}` : ''}
                          </p>
                        </div>
                        {canManage && member.role !== 'owner' ? (
                          <>
                            <select
                              value={member.role}
                              onChange={(e) => updateMember(member, { role: e.target.value })}
                              disabled={busy === `member-${member.id}`}
                              className={`${SELECT} w-auto py-1.5 text-xs`}
                            >
                              {ROLES.map((role) => (
                                <option key={role.id} value={role.id}>{role.label}</option>
                              ))}
                            </select>
                            <button
                              type="button"
                              onClick={() => removeMember(member)}
                              disabled={busy === `remove-${member.id}`}
                              className="rounded-lg p-1.5 text-red-400 hover:bg-red-50 hover:text-red-600 disabled:opacity-50"
                              title="Remove member"
                            >
                              {busy === `remove-${member.id}` ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
                            </button>
                          </>
                        ) : (
                          <span className="rounded-full border border-primary-100 bg-primary-50 px-2 py-0.5 text-[10px] font-semibold text-primary-600">
                            {titleCase(member.role)}
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </Section>
            ) : tab === 'invite' ? (
              <Section title="Invite a colleague" subtitle="If they already have a Ostade account, they are added immediately. Otherwise the invitation waits for them.">
                {!canManage ? (
                  <Empty icon={ShieldCheck} title="Only owners and admins can invite" text="Ask your firm owner to send the invitation." />
                ) : (
                  <form onSubmit={sendInvite} className="space-y-3">
                    <div className="grid gap-3 sm:grid-cols-2">
                      <Field label="Email">
                        <input type="email" value={invite.email} onChange={(e) => setInvite({ ...invite, email: e.target.value })} className={INPUT} placeholder="colleague@firm.dz" />
                      </Field>
                      <Field label="Role" hint={ROLE_NOTE[invite.role] || ''}>
                        <select value={invite.role} onChange={(e) => setInvite({ ...invite, role: e.target.value })} className={SELECT}>
                          {ROLES.map((role) => (
                            <option key={role.id} value={role.id}>{role.label}</option>
                          ))}
                        </select>
                      </Field>
                    </div>
                    <Field label="Title (optional)">
                      <input value={invite.title} onChange={(e) => setInvite({ ...invite, title: e.target.value })} className={INPUT} placeholder="Associate, Partner, Legal secretary…" />
                    </Field>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="text-[11px] text-primary-400">
                        Or share the invite link: <span className="font-medium text-primary-600">{inviteLink}</span>
                      </p>
                      <button type="submit" disabled={busy === 'invite'} className="btn-primary inline-flex items-center gap-2 py-2 text-sm disabled:opacity-50">
                        {busy === 'invite' ? <Loader2 className="h-4 w-4 animate-spin" /> : <UserPlus className="h-4 w-4" />}
                        Send invitation
                      </button>
                    </div>
                  </form>
                )}

                <div className="mt-4 rounded-xl border border-primary-100 bg-primary-50/40 p-3">
                  <p className="text-[10px] font-semibold uppercase tracking-wide text-primary-400">What each role can do</p>
                  <div className="mt-2 grid gap-2 sm:grid-cols-2">
                    {['owner', ...ROLES.map((role) => role.id)].map((role) => (
                      <div key={role} className="flex items-start gap-2">
                        <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-accent-500" />
                        <p className="text-[11px] text-primary-600">
                          <span className="font-semibold text-primary-900">{titleCase(role)}</span> — {ROLE_NOTE[role]}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              </Section>
            ) : (
              <Section title="Firm details" subtitle="Shown on shared documents and in the client portal.">
                {!canManage ? (
                  <Empty icon={ShieldCheck} title="Only owners and admins can edit" text="Your firm owner manages the firm details." />
                ) : (
                  <form onSubmit={saveSettings} className="space-y-3">
                    <div className="grid gap-3 sm:grid-cols-2">
                      <Field label="Firm name">
                        <input value={settings.name} onChange={(e) => setSettings({ ...settings, name: e.target.value })} className={INPUT} required />
                      </Field>
                      <Field label="City">
                        <input value={settings.city} onChange={(e) => setSettings({ ...settings, city: e.target.value })} className={INPUT} />
                      </Field>
                      <Field label="Address" className="sm:col-span-2">
                        <input value={settings.address} onChange={(e) => setSettings({ ...settings, address: e.target.value })} className={INPUT} />
                      </Field>
                      <Field label="Phone">
                        <input value={settings.phone} onChange={(e) => setSettings({ ...settings, phone: e.target.value })} className={INPUT} />
                      </Field>
                      <Field label="Email">
                        <input type="email" value={settings.email} onChange={(e) => setSettings({ ...settings, email: e.target.value })} className={INPUT} />
                      </Field>
                      <Field label="Website">
                        <input value={settings.website} onChange={(e) => setSettings({ ...settings, website: e.target.value })} className={INPUT} placeholder="https://" />
                      </Field>
                      <Field label="Bar association">
                        <input value={settings.bar_association} onChange={(e) => setSettings({ ...settings, bar_association: e.target.value })} className={INPUT} />
                      </Field>
                    </div>
                    <Field label="Description">
                      <textarea value={settings.description} onChange={(e) => setSettings({ ...settings, description: e.target.value })} className={TEXTAREA} />
                    </Field>
                    <div className="flex justify-end">
                      <button type="submit" disabled={busy === 'settings'} className="btn-primary inline-flex items-center gap-2 py-2 text-sm disabled:opacity-50">
                        {busy === 'settings' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />}
                        Save changes
                      </button>
                    </div>
                  </form>
                )}
              </Section>
            )}
          </>
        )}
      </div>
    </div>
  )
}
