'use client'

import { useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { Mail, Lock, User, Eye, EyeOff, Loader2, Scale, BadgeCheck, MapPin, Building2, Users, Briefcase, UserCircle } from 'lucide-react'
import { api, setSession } from '@/lib/api'

const JURISDICTIONS = [
  'Algeria', 'Morocco', 'Tunisia', 'Egypt', 'Jordan', 'Lebanon', 'Saudi Arabia', 'United Arab Emirates',
  'Qatar', 'Kuwait', 'France', 'Belgium', 'United Kingdom', 'United States', 'Canada', 'Other',
]

export default function Register() {
  const router = useRouter()
  const [accountType, setAccountType] = useState('lawyer')
  const [form, setForm] = useState({
    full_name: '',
    username: '',
    email: '',
    password: '',
    confirmPassword: '',
    bar_number: '',
    jurisdiction: '',
    location: '',
    headline: '',
    practice_areas: '',
    organization_type: 'person',
    organization: '',
  })
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const update = (e) => setForm({ ...form, [e.target.name]: e.target.value })

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')

    if (form.password !== form.confirmPassword) {
      setError('Passwords do not match')
      return
    }
    if (form.password.length < 8) {
      setError('Password must be at least 8 characters')
      return
    }

    setLoading(true)
    const isGuest = accountType === 'guest'
    try {
      const data = await api('/api/auth/register', {
        method: 'POST',
        auth: false,
        body: isGuest ? {
          email: form.email,
          username: form.username,
          password: form.password,
          full_name: form.full_name,
          account_type: 'guest',
          organization_type: form.organization_type,
          organization: form.organization_type === 'company' ? form.organization : undefined,
          country: form.jurisdiction,
          location: form.location,
        } : {
          email: form.email,
          username: form.username,
          password: form.password,
          full_name: form.full_name,
          account_type: 'lawyer',
          headline: form.headline,
          bar_number: form.bar_number,
          jurisdiction: form.jurisdiction,
          location: form.location,
          practice_areas: form.practice_areas.split(',').map((a) => a.trim()).filter(Boolean),
        },
      })
      setSession(data.access_token, data.user)
      window.dispatchEvent(new Event('mizan-session'))
      router.push('/feed')
    } catch (err) {
      setError(err.message || 'Registration failed')
      setLoading(false)
    }
  }

  const inputClass = 'w-full pl-10 pr-4 py-3 border border-primary-200 rounded-lg text-primary-900 focus:ring-2 focus:ring-primary-600 focus:border-primary-600 outline-none'

  return (
    <div className="min-h-screen bg-gradient-hero py-12 px-4">
      <div className="max-w-2xl mx-auto">
        <div className="bg-white rounded-2xl shadow-xl border border-primary-100 p-8">
          <div className="text-center mb-8">
            <div className="w-14 h-14 rounded-2xl bg-primary-800 flex items-center justify-center mx-auto mb-4">
              <Scale className="w-7 h-7 text-accent-400" />
            </div>
            <h1 className="text-2xl font-serif font-bold text-primary-900 mb-1">Join Ostade</h1>
            <p className="text-primary-500 text-sm">Choose your account type — membership is for lawyers, guests can read and contact.</p>
          </div>

          <div className="grid grid-cols-2 gap-3 mb-6">
            {[
              { id: 'lawyer', title: 'I am a lawyer', desc: 'Full membership: post, endorse, FileManager', icon: Scale },
              { id: 'guest', title: 'I represent a person or company', desc: 'Read the feed and contact lawyers', icon: Users },
            ].map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() => setAccountType(opt.id)}
                className={`text-left rounded-xl border p-4 transition-all ${accountType === opt.id ? 'border-accent-500 bg-accent-50/50 ring-2 ring-accent-400/40' : 'border-primary-100 hover:border-primary-300'}`}
              >
                <opt.icon className={`w-5 h-5 mb-2 ${accountType === opt.id ? 'text-accent-600' : 'text-primary-300'}`} />
                <p className={`text-sm font-semibold ${accountType === opt.id ? 'text-primary-900' : 'text-primary-700'}`}>{opt.title}</p>
                <p className="text-[11px] text-primary-400 mt-0.5 leading-snug">{opt.desc}</p>
              </button>
            ))}
          </div>

          {error && <div className="bg-red-50 text-red-700 text-sm p-4 rounded-lg mb-6 border border-red-100">{error}</div>}

          <form onSubmit={handleSubmit} className="space-y-5">
            {accountType === 'guest' && (
              <div className="bg-primary-50/60 border border-primary-100 rounded-lg p-3">
                <p className="text-xs font-medium text-primary-700 mb-2">I am registering as…</p>
                <div className="flex gap-2">
                  {[
                    { id: 'person', label: 'An individual', icon: UserCircle },
                    { id: 'company', label: 'A company', icon: Briefcase },
                  ].map((t) => (
                    <label key={t.id} className={`flex items-center gap-2 text-xs px-3 py-2 rounded-lg cursor-pointer border transition-colors ${form.organization_type === t.id ? 'bg-white border-primary-500 text-primary-900' : 'border-transparent text-primary-600 hover:bg-white/60'}`}>
                      <input type="radio" name="organization_type" value={t.id} checked={form.organization_type === t.id} onChange={update} className="accent-primary-800" />
                      <t.icon className="w-3.5 h-3.5" /> {t.label}
                    </label>
                  ))}
                </div>
              </div>
            )}

            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-primary-800 mb-2">
                  {accountType === 'guest' ? (form.organization_type === 'company' ? 'Company name' : 'Your name') : 'Full name'}
                </label>
                <div className="relative">
                  <User className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-primary-300" />
                  <input name="full_name" value={form.full_name} onChange={update} className={inputClass} placeholder={accountType === 'guest' && form.organization_type === 'company' ? 'Jonalna Trading LLC' : 'Amina Benali'} required />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-primary-800 mb-2">Profile handle</label>
                <div className="relative">
                  <span className="absolute left-3 top-1/2 -translate-y-1/2 text-primary-300 text-sm">@</span>
                  <input
                    name="username"
                    value={form.username}
                    onChange={update}
                    className={inputClass}
                    placeholder="amina.benali"
                    pattern="[a-zA-Z0-9._-]{3,40}"
                    title="3-40 characters: letters, numbers, dot, dash or underscore"
                    required
                  />
                </div>
              </div>
            </div>

            {accountType === 'lawyer' ? (
              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-primary-800 mb-2">Bar number</label>
                  <div className="relative">
                    <BadgeCheck className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-primary-300" />
                    <input name="bar_number" value={form.bar_number} onChange={update} className={inputClass} placeholder="DZ-2019-4471" required />
                  </div>
                </div>
                <div>
                  <label className="block text-sm font-medium text-primary-800 mb-2">Jurisdiction</label>
                  <div className="relative">
                    <Scale className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-primary-300" />
                    <select name="jurisdiction" value={form.jurisdiction} onChange={update} className={inputClass} required>
                      <option value="">Select jurisdiction</option>
                      {JURISDICTIONS.map((j) => <option key={j} value={j}>{j}</option>)}
                    </select>
                  </div>
                </div>
              </div>
            ) : (
              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-primary-800 mb-2">Country</label>
                  <div className="relative">
                    <Scale className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-primary-300" />
                    <select name="jurisdiction" value={form.jurisdiction} onChange={update} className={inputClass} required>
                      <option value="">Select country</option>
                      {JURISDICTIONS.map((j) => <option key={j} value={j}>{j}</option>)}
                    </select>
                  </div>
                  <p className="text-[11px] text-primary-400 mt-1">Ostade answers under this country&apos;s law by default.</p>
                </div>
                {form.organization_type === 'company' && (
                  <div>
                    <label className="block text-sm font-medium text-primary-800 mb-2">Organisation / trading name</label>
                    <div className="relative">
                      <Building2 className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-primary-300" />
                      <input name="organization" value={form.organization} onChange={update} className={inputClass} placeholder="Jonalna Trading LLC" />
                    </div>
                  </div>
                )}
              </div>
            )}

            <div className={`grid ${accountType === 'lawyer' ? 'sm:grid-cols-2' : 'grid-cols-1'} gap-4`}>
              <div>
                <label className="block text-sm font-medium text-primary-800 mb-2">City</label>
                <div className="relative">
                  <MapPin className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-primary-300" />
                  <input name="location" value={form.location} onChange={update} className={inputClass} placeholder="Algiers" />
                </div>
              </div>
              {accountType === 'lawyer' && (
                <div>
                  <label className="block text-sm font-medium text-primary-800 mb-2">Headline</label>
                  <div className="relative">
                    <Building2 className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-primary-300" />
                    <input name="headline" value={form.headline} onChange={update} className={inputClass} placeholder="Family law & mediation" />
                  </div>
                </div>
              )}
            </div>

            {accountType === 'lawyer' && (
              <div>
                <label className="block text-sm font-medium text-primary-800 mb-2">Practice areas</label>
                <input
                  name="practice_areas"
                  value={form.practice_areas}
                  onChange={update}
                  className="w-full px-4 py-3 border border-primary-200 rounded-lg text-primary-900 focus:ring-2 focus:ring-primary-600 focus:border-primary-600 outline-none"
                  placeholder="Family law, Mediation, Contracts"
                />
                <p className="text-xs text-primary-400 mt-1">Separate with commas. These appear on your profile and in the directory.</p>
              </div>
            )}

            <div>
              <label className="block text-sm font-medium text-primary-800 mb-2">Email</label>
              <div className="relative">
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-primary-300" />
                <input type="email" name="email" value={form.email} onChange={update} className={inputClass} placeholder="you@firm.com" required />
              </div>
            </div>

            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-primary-800 mb-2">Password</label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-primary-300" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    name="password"
                    value={form.password}
                    onChange={update}
                    className="w-full pl-10 pr-10 py-3 border border-primary-200 rounded-lg text-primary-900 focus:ring-2 focus:ring-primary-600 focus:border-primary-600 outline-none"
                    placeholder="At least 8 characters"
                    minLength={8}
                    required
                  />
                  <button type="button" onClick={() => setShowPassword(!showPassword)} className="absolute right-3 top-1/2 -translate-y-1/2 text-primary-300 hover:text-primary-600">
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-primary-800 mb-2">Confirm password</label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-primary-300" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    name="confirmPassword"
                    value={form.confirmPassword}
                    onChange={update}
                    className="w-full pl-10 pr-4 py-3 border border-primary-200 rounded-lg text-primary-900 focus:ring-2 focus:ring-primary-600 focus:border-primary-600 outline-none"
                    placeholder="Repeat password"
                    required
                  />
                </div>
              </div>
            </div>

            <button type="submit" disabled={loading} className="w-full btn-primary py-3 flex items-center justify-center gap-2 disabled:opacity-60">
              {loading ? <><Loader2 className="w-5 h-5 animate-spin" /> Creating your account...</> : (accountType === 'guest' ? 'Create my guest account' : 'Create my Ostade profile')}
            </button>
            {accountType === 'guest' && (
              <p className="text-xs text-primary-400 text-center leading-relaxed">
                Guest accounts are not listed in the lawyer directory and cannot publish. They can read the
                legal feed and message lawyers directly.
              </p>
            )}
          </form>

          <div className="mt-6 text-center text-sm text-primary-600">
            Already a member?{' '}
            <Link href="/login" className="text-primary-800 font-semibold hover:underline">Sign in</Link>
          </div>
        </div>
        <p className="text-center text-xs text-primary-400 mt-6 max-w-md mx-auto">
          Your documents are never uploaded to Ostade. FileManager writes them to this computer, inside a folder tied to
          your account.
        </p>
      </div>
    </div>
  )
}
