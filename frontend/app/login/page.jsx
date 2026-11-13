'use client'

import { useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { Mail, Lock, Eye, EyeOff, Loader2, Scale } from 'lucide-react'
import { api, setSession } from '@/lib/api'

export default function Login() {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')

    try {
      const data = await api('/api/auth/login', { method: 'POST', body: { email, password }, auth: false })
      setSession(data.access_token, data.user)
      window.dispatchEvent(new Event('mizan-session'))
      router.push('/feed')
    } catch (err) {
      setError(err.message || 'Unable to sign in')
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-hero flex items-center justify-center py-12 px-4">
      <div className="max-w-md w-full">
        <div className="bg-white rounded-2xl shadow-xl border border-primary-100 p-8">
          <div className="text-center mb-8">
            <div className="w-14 h-14 rounded-2xl bg-primary-800 flex items-center justify-center mx-auto mb-4">
              <Scale className="w-7 h-7 text-accent-400" />
            </div>
            <h1 className="text-2xl font-serif font-bold text-primary-900 mb-1">Welcome back to Ostade</h1>
            <p className="text-primary-500 text-sm">Sign in to your lawyers workspace</p>
          </div>

          {error && (
            <div className="bg-red-50 text-red-700 text-sm p-4 rounded-lg mb-6 border border-red-100">{error}</div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="block text-sm font-medium text-primary-800 mb-2">Email</label>
              <div className="relative">
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-primary-300" />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full pl-10 pr-4 py-3 border border-primary-200 rounded-lg text-primary-900 focus:ring-2 focus:ring-primary-600 focus:border-primary-600 outline-none"
                  placeholder="you@firm.com"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-primary-800 mb-2">Password</label>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-primary-300" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full pl-10 pr-12 py-3 border border-primary-200 rounded-lg text-primary-900 focus:ring-2 focus:ring-primary-600 focus:border-primary-600 outline-none"
                  placeholder="••••••••"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-primary-300 hover:text-primary-600"
                >
                  {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full btn-primary py-3 flex items-center justify-center gap-2 disabled:opacity-60"
            >
              {loading ? <><Loader2 className="w-5 h-5 animate-spin" /> Signing in...</> : 'Sign in'}
            </button>
          </form>

          <div className="mt-6 text-center text-sm text-primary-600">
            No account yet?{' '}
            <Link href="/register" className="text-primary-800 font-semibold hover:underline">Join Ostade</Link>
          </div>
        </div>
        <p className="text-center text-xs text-primary-400 mt-6">
          Ostade is restricted to licensed lawyers. Accounts are tied to a bar registration number.
        </p>
      </div>
    </div>
  )
}
