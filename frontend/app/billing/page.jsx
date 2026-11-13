'use client'

import { useCallback, useEffect, useMemo, useState } from 'react'
import { useRouter } from 'next/navigation'
import {
  AlertTriangle,
  BadgeCheck,
  Building2,
  Check,
  CheckCircle2,
  Clock3,
  Copy,
  CreditCard,
  Crown,
  Loader2,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Wallet,
  XCircle,
} from 'lucide-react'
import { api, getStoredUser, getToken, setStoredUser } from '@/lib/api'
import { localeFor } from '@/lib/locale'
import { useI18n } from '@/lib/i18n'

const PLAN_ICONS = { free: Sparkles, pro: Crown, enterprise: Building2 }
const METHOD_ICONS = { cib: CreditCard, edahabia: Smartphone, paypal: Wallet }

const STATUS_STYLES = {
  pending: 'bg-amber-50 text-amber-700 border-amber-200',
  submitted: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  confirmed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  rejected: 'bg-red-50 text-red-700 border-red-200',
  cancelled: 'bg-primary-50 text-primary-500 border-primary-200',
}

const STATUS_LABELS = {
  pending: 'Pending',
  submitted: 'Awaiting verification',
  confirmed: 'Paid',
  rejected: 'Rejected',
  cancelled: 'Cancelled',
}

function formatMoney(amount, currency) {
  return `${Number(amount || 0).toLocaleString('en-US')} ${currency || 'DZD'}`
}

function formatDate(value, locale) {
  if (!value) return '—'
  const date = new Date(value.endsWith('Z') ? value : `${value}Z`)
  if (Number.isNaN(date.getTime())) return '—'
  return date.toLocaleDateString(locale, { day: 'numeric', month: 'short', year: 'numeric' })
}

function StatusBadge({ status }) {
  const label = STATUS_LABELS[status] || status
  return (
    <span className={`inline-flex items-center gap-1 text-[10px] font-semibold px-2 py-0.5 rounded-full border ${STATUS_STYLES[status] || STATUS_STYLES.pending}`}>
      {label}
    </span>
  )
}

function PlanCard({ plan, current, selected, onSelect, highlight, trialDays }) {
  const Icon = PLAN_ICONS[plan.id] || Sparkles
  const isCurrent = current === plan.id
  const isFree = plan.id === 'free'
  const storage = plan.max_file_mb >= 1024 ? `${Math.round(plan.max_file_mb / 1024)} GB` : `${plan.max_file_mb} MB`
  const features = isFree
    ? ['Basic document tools']
    : plan.id === 'pro'
      ? ['Ostade AI & voice', 'Everything in Free', 'Priority support', trialDays ? `${trialDays}-day free trial for new accounts` : null].filter(Boolean)
      : ['Everything in Pro', 'Ostade AI & voice', 'Priority support', 'Shared team library']

  return (
    <div
      className={`relative bg-white rounded-2xl border p-5 flex flex-col transition-all ${
        highlight ? 'border-accent-400 ring-2 ring-accent-200 shadow-lg' : 'border-primary-100'
      }`}
    >
      {highlight && (
        <span className="absolute -top-2.5 start-4 text-[9px] uppercase tracking-wide bg-accent-500 text-primary-950 font-bold px-2 py-0.5 rounded-full">
          {plan.id === 'pro' ? 'Popular' : 'Best value'}
        </span>
      )}
      <div className="flex items-center justify-between gap-2">
        <span className={`w-10 h-10 rounded-xl flex items-center justify-center ${isFree ? 'bg-primary-50 text-primary-600' : 'bg-primary-800 text-accent-400'}`}>
          <Icon className="w-5 h-5" />
        </span>
        {isCurrent && (
          <span className="text-[10px] font-semibold uppercase tracking-wide bg-emerald-50 text-emerald-700 px-2 py-0.5 rounded-full">
            Current plan
          </span>
        )}
      </div>

      <h3 className="text-lg font-serif font-bold text-primary-900 mt-3">{plan.id === 'free' ? 'Free' : plan.id === 'pro' ? 'Pro' : 'Enterprise'}</h3>
      <p className="mt-1">
        <span className="text-2xl font-bold text-primary-900">{isFree ? '0' : Number(plan.price).toLocaleString('en-US')}</span>{' '}
        <span className="text-xs text-primary-400">{plan.currency}</span>
        <span className="text-[11px] text-primary-400"> / {isFree ? 'Free forever' : 'per month'}</span>
      </p>
      {plan.usd_approx ? <p className="text-[10px] text-primary-300 mt-0.5">≈ ${plan.usd_approx} USD</p> : <p className="text-[10px] text-primary-300 mt-0.5">No card required</p>}

      <dl className="mt-4 space-y-1.5 text-[11px]">
        <div className="flex items-center justify-between gap-2">
          <dt className="text-primary-500">Storage per file</dt>
          <dd className="font-semibold text-primary-800">{storage}</dd>
        </div>
        <div className="flex items-center justify-between gap-2">
          <dt className="text-primary-500">Conversions per day</dt>
          <dd className="font-semibold text-primary-800">{plan.daily_conversions == null ? 'Unlimited' : plan.daily_conversions}</dd>
        </div>
        <div className="flex items-center justify-between gap-2">
          <dt className="text-primary-500">OCR pages per month</dt>
          <dd className="font-semibold text-primary-800">{plan.ocr_pages_month == null ? 'Unlimited' : plan.ocr_pages_month}</dd>
        </div>
      </dl>

      <ul className="mt-4 space-y-1.5 flex-1">
        {features.map((feature) => (
          <li key={feature} className="flex items-start gap-1.5 text-[11px] text-primary-600">
            <Check className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
            <span>{feature}</span>
          </li>
        ))}
      </ul>

      <button
        type="button"
        disabled={isCurrent}
        onClick={() => onSelect(plan)}
        className={`mt-4 w-full py-2 rounded-lg text-xs font-semibold transition-colors ${
          isCurrent
            ? 'bg-primary-50 text-primary-300 cursor-default'
            : highlight
              ? 'btn-primary'
              : 'btn-secondary'
        }`}
      >
        {isCurrent ? 'Current plan' : isFree ? 'Downgrade' : selected ? 'Continue' : 'Upgrade'}
      </button>
    </div>
  )
}

export default function BillingPage() {
  const router = useRouter()
  const { lang, t } = useI18n()
  const locale = localeFor(lang)

  const [user, setUser] = useState(null)
  const [me, setMe] = useState(null)
  const [catalog, setCatalog] = useState(null)
  const [selectedPlan, setSelectedPlan] = useState(null)
  const [method, setMethod] = useState('cib')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [creating, setCreating] = useState(false)
  const [downgrading, setDowngrading] = useState(false)
  const [activeRequest, setActiveRequest] = useState(null)
  const [txReference, setTxReference] = useState('')
  const [txNote, setTxNote] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [cancellingId, setCancellingId] = useState(null)
  const [copied, setCopied] = useState(false)
  const [adminKey, setAdminKey] = useState('')
  const [adminRequests, setAdminRequests] = useState([])
  const [adminLoading, setAdminLoading] = useState(false)
  const [confirmingId, setConfirmingId] = useState(null)
  const [checkoutBusy, setCheckoutBusy] = useState(false)
  const [checkoutFallback, setCheckoutFallback] = useState('')

  useEffect(() => {
    if (!getToken()) {
      router.replace('/login')
      return
    }
    const current = getStoredUser()
    if (!current || current.role === 'guest') {
      router.replace('/feed')
      return
    }
    setUser(current)
  }, [router])

  const loadMe = useCallback(async () => {
    const data = await api('/api/billing/me')
    setMe(data)
    return data
  }, [])

  const loadAdmin = useCallback(async () => {
    if (!me?.is_admin) return
    setAdminLoading(true)
    try {
      const data = await api('/api/billing/admin/requests', {
        headers: adminKey.trim() ? { 'X-Admin-Key': adminKey.trim() } : {},
      })
      setAdminRequests(data.requests || [])
    } catch {
      setAdminRequests([])
    } finally {
      setAdminLoading(false)
    }
  }, [me?.is_admin, adminKey])

  useEffect(() => {
    if (!user) return
    let cancelled = false
    ;(async () => {
      setLoading(true)
      setError('')
      try {
        const [plans, mine] = await Promise.all([api('/api/billing/plans'), api('/api/billing/me')])
        if (cancelled) return
        setCatalog(plans)
        setMe(mine)
        const preferred = plans.paid_plans?.includes(mine.plan) ? null : 'pro'
        setSelectedPlan(preferred)
      } catch (err) {
        if (!cancelled) setError(err.message || 'Could not load billing information.')
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()
    return () => { cancelled = true }
  }, [user])

  useEffect(() => {
    if (me?.is_admin) loadAdmin()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [me?.is_admin, adminKey])

  const plans = catalog?.plans || []
  const methods = catalog?.methods || ['cib', 'edahabia', 'paypal']
  const currentPlan = me?.plan || 'free'

  const openRequest = useMemo(() => {
    if (!me?.requests) return null
    return me.requests.find((request) => ['pending', 'submitted'].includes(request.status) && request.plan === selectedPlan) || null
  }, [me, selectedPlan])

  const shownRequest = activeRequest || openRequest

  const payDetails = useMemo(() => {
    if (!catalog || !shownRequest) return []
    const rows = []
    if (shownRequest.method === 'cib' && catalog.cib_account) rows.push(['CIB account', catalog.cib_account])
    if (shownRequest.method === 'edahabia' && catalog.edahabia_account) rows.push(['Edahabia account', catalog.edahabia_account])
    if (shownRequest.method === 'paypal' && catalog.paypal_email) rows.push(['PayPal', catalog.paypal_email])
    if (catalog.support_email) rows.push(['Support', catalog.support_email])
    return rows
  }, [catalog, shownRequest])

  const pickPlan = (plan) => {
    setError('')
    setNotice('')
    if (plan.id === 'free') {
      downgrade()
      return
    }
    setSelectedPlan(plan.id)
    setActiveRequest(null)
  }

  const downgrade = async () => {
    if (downgrading) return
    setDowngrading(true)
    setError('')
    setNotice('')
    try {
      await api('/api/billing/downgrade', { method: 'POST' })
      const mine = await loadMe()
      if (mine?.is_admin) loadAdmin()
      setSelectedPlan(null)
      setActiveRequest(null)
      setNotice('Downgraded to the Free plan.')
    } catch (err) {
      setError(err.message || 'Could not downgrade the plan.')
    } finally {
      setDowngrading(false)
    }
  }

  const createRequest = async () => {
    if (!selectedPlan || creating) return
    setCreating(true)
    setError('')
    setNotice('')
    try {
      const data = await api('/api/billing/requests', { method: 'POST', body: { plan: selectedPlan, method } })
      setActiveRequest(data.request)
      setTxReference('')
      setTxNote('')
      await loadMe()
      if (me?.is_admin) loadAdmin()
      setNotice('Payment request created.')
    } catch (err) {
      setError(err.message || 'Could not create the payment request.')
    } finally {
      setCreating(false)
    }
  }

  const payOnline = async () => {
    if (!selectedPlan || checkoutBusy) return
    setCheckoutBusy(true)
    setError('')
    setNotice('')
    setCheckoutFallback('')
    try {
      const data = await api('/api/billing/checkout', { method: 'POST', body: { plan: selectedPlan, method } })
      const url = data?.checkout?.checkout_url
      if (url) {
        window.location.assign(url)
        return
      }
      setCheckoutFallback('The payment provider did not return a checkout link. Use the manual payment below.')
    } catch (err) {
      if (err.status === 503) {
        setCheckoutFallback('Online checkout is not available right now. Use the manual CIB, Edahabia or PayPal flow below.')
      } else {
        setError(err.message || 'Could not start the online checkout.')
      }
    } finally {
      setCheckoutBusy(false)
    }
  }

  const submitPayment = async (e) => {
    e.preventDefault()
    if (!shownRequest || submitting) return
    if (txReference.trim().length < 2) {
      setError('Enter the transaction reference from your payment.')
      return
    }
    setSubmitting(true)
    setError('')
    setNotice('')
    try {
      const data = await api(`/api/billing/requests/${shownRequest.id}/submit`, {
        method: 'POST',
        body: { transaction_reference: txReference.trim(), note: txNote.trim() },
      })
      setActiveRequest(data.request)
      setTxReference('')
      setTxNote('')
      await loadMe()
      if (me?.is_admin) loadAdmin()
      setNotice('Payment submitted. An administrator will confirm it.')
    } catch (err) {
      setError(err.message || 'Could not submit the payment.')
    } finally {
      setSubmitting(false)
    }
  }

  const cancelRequest = async (request) => {
    if (!window.confirm(t('Cancel this payment request?'))) return
    setCancellingId(request.id)
    setError('')
    setNotice('')
    try {
      await api(`/api/billing/requests/${request.id}/cancel`, { method: 'POST' })
      if (activeRequest?.id === request.id) setActiveRequest(null)
      await loadMe()
      if (me?.is_admin) loadAdmin()
      setNotice('Request cancelled.')
    } catch (err) {
      setError(err.message || 'Could not cancel this request.')
    } finally {
      setCancellingId(null)
    }
  }

  const copyReference = async (reference) => {
    try {
      await navigator.clipboard?.writeText(reference)
      setCopied(true)
      setTimeout(() => setCopied(false), 1800)
    } catch {}
  }

  const confirmPayment = async (request) => {
    setConfirmingId(request.id)
    setError('')
    setNotice('')
    try {
      const data = await api(`/api/billing/requests/${request.id}/confirm`, {
        method: 'POST',
        headers: adminKey.trim() ? { 'X-Admin-Key': adminKey.trim() } : {},
      })
      const mine = await loadMe()
      if (data?.plan && user?.username && request.member?.username === user.username) {
        setStoredUser({ ...(getStoredUser() || {}), plan: data.plan })
      }
      if (mine?.is_admin) loadAdmin()
      setNotice('Payment confirmed. The plan is now active.')
    } catch (err) {
      setError(err.message || 'Could not confirm this payment.')
    } finally {
      setConfirmingId(null)
    }
  }

  const rejectPayment = async (request) => {
    if (!window.confirm(t('Reject this payment request?'))) return
    setConfirmingId(request.id)
    setError('')
    setNotice('')
    try {
      await api(`/api/billing/requests/${request.id}/reject`, {
        method: 'POST',
        body: { admin_note: 'Rejected by administrator' },
        headers: adminKey.trim() ? { 'X-Admin-Key': adminKey.trim() } : {},
      })
      await loadMe()
      loadAdmin()
      setNotice('Payment request rejected.')
    } catch (err) {
      setError(err.message || 'Could not reject this payment.')
    } finally {
      setConfirmingId(null)
    }
  }

  if (!user || (loading && !me)) {
    return (
      <div className="min-h-screen flex items-center justify-center text-primary-400">
        <Loader2 className="w-5 h-5 animate-spin me-2" /> Loading billing…
      </div>
    )
  }

  const selectedDefinition = plans.find((plan) => plan.id === selectedPlan)
  const needsPayment = selectedPlan && selectedPlan !== currentPlan && selectedPlan !== 'free'

  return (
    <div className="bg-gradient-hero min-h-screen py-8">
      <div className="container mx-auto px-4 max-w-6xl">
        <div className="bg-white rounded-2xl border border-primary-100 p-6 mb-5">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="flex items-start gap-4">
              <span className="w-14 h-14 rounded-2xl bg-primary-800 text-accent-400 flex items-center justify-center shadow-lg shadow-primary-800/25">
                <CreditCard className="w-6 h-6" />
              </span>
              <div>
                <h1 className="text-2xl font-serif font-bold text-primary-900">Plans &amp; billing</h1>
                <p className="text-sm text-primary-500 mt-1 max-w-xl">Manage your subscription and payment methods.</p>
              </div>
            </div>
            <div className="rounded-xl border border-primary-100 bg-primary-50/50 px-4 py-3">
              <p className="text-[10px] uppercase tracking-wide text-primary-400">Your plan</p>
              <p className="text-sm font-semibold text-primary-900 mt-0.5">
                {me?.trial_active
                  ? lang === 'ar'
                    ? 'تجربة Pro'
                    : lang === 'fr'
                      ? 'Essai Pro'
                      : 'Pro trial'
                  : currentPlan === 'free'
                    ? 'Free'
                    : currentPlan === 'pro'
                      ? 'Pro'
                      : currentPlan === 'enterprise'
                        ? 'Enterprise'
                        : currentPlan}
              </p>
              <p className="text-[10px] text-primary-400">
                {me?.trial_active ? (
                  lang === 'ar'
                    ? `${me.trial_days_left} ${me.trial_days_left === 1 ? 'يوم متبقٍ' : 'أيام متبقية'}`
                    : lang === 'fr'
                      ? `${me.trial_days_left} jour${me.trial_days_left > 1 ? 's' : ''} restant${me.trial_days_left > 1 ? 's' : ''}`
                      : `${me.trial_days_left} day${me.trial_days_left === 1 ? '' : 's'} left`
                ) : currentPlan === 'free' ? (
                  'Free forever'
                ) : (
                  <>
                    {formatMoney(plans.find((plan) => plan.id === currentPlan)?.price || 0, 'DZD')} / <span>month</span>
                  </>
                )}
              </p>
            </div>
          </div>
        </div>

        {me?.trial_active && (
          <div className="mb-4 flex flex-wrap items-center gap-3 rounded-2xl border border-accent-300 bg-accent-50 px-4 py-3">
            <span className="w-9 h-9 rounded-xl bg-accent-400 text-primary-950 flex items-center justify-center shrink-0">
              <Sparkles className="w-4 h-4" />
            </span>
            <div className="flex-1 min-w-[220px]">
              <p className="text-sm font-semibold text-primary-900">
                {lang === 'ar'
                  ? 'تجربة Pro مجانية لمدة 7 أيام'
                  : lang === 'fr'
                    ? 'Essai Pro gratuit de 7 jours'
                    : 'Your 7-day Pro trial is active'}
              </p>
              <p className="text-[11px] text-primary-600 mt-0.5">
                {lang === 'ar'
                  ? `تستفيد من مزايا Pro حتى ${formatDate(me.trial_ends_at, locale)}. بعدها تعود إلى Free إن لم تشترك.`
                  : lang === 'fr'
                    ? `Profitez des avantages Pro jusqu’au ${formatDate(me.trial_ends_at, locale)}. Ensuite, retour à Free sans abonnement.`
                    : `Enjoy Pro features until ${formatDate(me.trial_ends_at, locale)}. After that you return to Free unless you subscribe.`}
              </p>
            </div>
            <button
              type="button"
              onClick={() => {
                setSelectedPlan('pro')
                setActiveRequest(null)
              }}
              className="text-xs font-semibold bg-primary-900 text-white px-3 py-2 rounded-lg hover:bg-primary-800"
            >
              {lang === 'ar' ? 'الاحتفاظ بـ Pro' : lang === 'fr' ? 'Garder Pro' : 'Keep Pro'}
            </button>
          </div>
        )}

        {me?.trial_ends_at && !me?.trial_active && currentPlan === 'free' && (
          <div className="mb-4 flex flex-wrap items-center gap-3 rounded-2xl border border-amber-300 bg-amber-50 px-4 py-3">
            <span className="w-9 h-9 rounded-xl bg-amber-400 text-primary-950 flex items-center justify-center shrink-0">
              <Clock3 className="w-4 h-4" />
            </span>
            <div className="flex-1 min-w-[220px]">
              <p className="text-sm font-semibold text-primary-900">
                {lang === 'ar'
                  ? 'انتهت تجربة Pro'
                  : lang === 'fr'
                    ? 'Votre essai Pro est terminé'
                    : 'Your Pro trial has ended'}
              </p>
              <p className="text-[11px] text-primary-600 mt-0.5">
                {lang === 'ar'
                  ? 'واصل الاستفادة من أستاذ والحدود الموسّعة عبر خطة Pro بـ 2,000 د.ج شهريًا.'
                  : lang === 'fr'
                    ? 'Continuez avec Ostade et les limites élargies grâce à Pro à 2 000 DZD par mois.'
                    : 'Keep Ostade and the expanded limits with Pro at 2,000 DZD per month.'}
              </p>
            </div>
            <button
              type="button"
              onClick={() => {
                setSelectedPlan('pro')
                setActiveRequest(null)
              }}
              className="text-xs font-semibold bg-primary-900 text-white px-3 py-2 rounded-lg hover:bg-primary-800"
            >
              {lang === 'ar' ? 'ترقية إلى Pro' : lang === 'fr' ? 'Passer à Pro' : 'Upgrade to Pro'}
            </button>
          </div>
        )}

        {error && (
          <div className="mb-4 flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span className="flex-1">{error}</span>
            <button type="button" onClick={() => setError('')} className="text-red-400 hover:text-red-700">Dismiss</button>
          </div>
        )}
        {notice && (
          <div className="mb-4 flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span className="flex-1">{notice}</span>
            <button type="button" onClick={() => setNotice('')} className="text-emerald-500 hover:text-emerald-800">Dismiss</button>
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
          <h2 className="text-sm font-semibold text-primary-900">Choose a plan</h2>
          <p className="text-[10px] text-primary-400 flex items-center gap-1.5">
            <ShieldCheck className="w-3.5 h-3.5" />
            Secure manual verification — no card details are stored in Ostade.
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-4 mb-6">
          {plans.map((plan) => (
            <PlanCard
              key={plan.id}
              plan={plan}
              current={currentPlan}
              selected={selectedPlan === plan.id}
              onSelect={pickPlan}
              highlight={plan.id === 'pro'}
              trialDays={catalog?.trial_days}
            />
          ))}
        </div>

        {needsPayment && (
          <div className="bg-white rounded-2xl border border-primary-100 p-5 mb-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-sm font-semibold text-primary-900">Payment method</h2>
                <p className="text-[11px] text-primary-400 mt-0.5">
                  {selectedDefinition ? formatMoney(selectedDefinition.price, selectedDefinition.currency) : ''} · {selectedPlan === 'pro' ? 'Pro' : 'Enterprise'} · <span>per month</span>
                </p>
              </div>
              {!shownRequest && (
                <button type="button" onClick={createRequest} disabled={creating} className="btn-primary text-sm py-2 inline-flex items-center gap-2 disabled:opacity-60">
                  {creating ? <Loader2 className="w-4 h-4 animate-spin" /> : <CreditCard className="w-4 h-4" />}
                  Create payment request
                </button>
              )}
            </div>

            {!shownRequest && catalog?.online_checkout && (
              <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50/60 p-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="min-w-0">
                    <p className="flex items-center gap-1.5 text-xs font-semibold text-emerald-900">
                      <ShieldCheck className="h-3.5 w-3.5" /> Pay online now
                    </p>
                    <p className="mt-0.5 text-[11px] text-emerald-800/80">
                      Card, CIB or Edahabia through Chargily. The plan activates automatically once the payment is confirmed.
                      {catalog.checkout_mode === 'test' ? ' Test mode — no real money is charged.' : ''}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={payOnline}
                    disabled={checkoutBusy}
                    className="inline-flex items-center gap-2 rounded-lg bg-emerald-700 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-emerald-800 disabled:opacity-60"
                  >
                    {checkoutBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <CreditCard className="h-4 w-4" />}
                    Pay online
                  </button>
                </div>
                {checkoutFallback ? (
                  <p className="mt-2 rounded-lg bg-white/70 px-2.5 py-2 text-[11px] text-emerald-900">{checkoutFallback}</p>
                ) : null}
              </div>
            )}

            {!shownRequest && (
              <div className="grid sm:grid-cols-3 gap-2 mt-4">
                {methods.map((id) => {
                  const Icon = METHOD_ICONS[id] || CreditCard
                  const active = method === id
                  return (
                    <button
                      key={id}
                      type="button"
                      onClick={() => setMethod(id)}
                      className={`flex items-center gap-2.5 rounded-xl border px-3 py-2.5 text-left transition-all ${
                        active ? 'border-primary-800 bg-primary-50/60 ring-1 ring-primary-800' : 'border-primary-100 hover:border-primary-200 hover:bg-primary-50/30'
                      }`}
                    >
                      <span className={`w-8 h-8 rounded-lg flex items-center justify-center ${active ? 'bg-primary-800 text-accent-400' : 'bg-primary-50 text-primary-500'}`}>
                        <Icon className="w-4 h-4" />
                      </span>
                      <span className="min-w-0">
                        <span className="block text-xs font-semibold text-primary-900">
                          {id === 'cib' ? 'CIB card' : id === 'edahabia' ? 'Edahabia card' : 'PayPal'}
                        </span>
                        <span className="block text-[10px] text-primary-400">
                          {id === 'cib' ? 'Algerian interbank card' : id === 'edahabia' ? 'Algérie Poste card' : 'International payment'}
                        </span>
                      </span>
                      {active && <Check className="w-3.5 h-3.5 text-primary-800 ms-auto" />}
                    </button>
                  )
                })}
              </div>
            )}

            {shownRequest && (
              <div className="mt-4 rounded-xl border border-primary-100 bg-primary-50/40 p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-[10px] uppercase tracking-wide text-primary-400">Payment reference</p>
                    <div className="flex items-center gap-2 mt-1">
                      <code className="text-base font-bold tracking-wider text-primary-900">{shownRequest.reference}</code>
                      <button type="button" onClick={() => copyReference(shownRequest.reference)} className="p-1 rounded text-primary-400 hover:text-primary-800 hover:bg-white" title="Copy reference">
                        {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                      </button>
                    </div>
                    <p className="text-[11px] text-primary-500 mt-1">
                      {formatMoney(shownRequest.amount, shownRequest.currency)} · {shownRequest.plan === 'pro' ? 'Pro' : 'Enterprise'} · {shownRequest.method === 'cib' ? 'CIB card' : shownRequest.method === 'edahabia' ? 'Edahabia card' : 'PayPal'}
                    </p>
                  </div>
                  <StatusBadge status={shownRequest.status} />
                </div>

                <div className="mt-3 rounded-lg bg-white border border-primary-100 p-3">
                  <p className="text-[11px] font-semibold text-primary-800 flex items-center gap-1.5">
                    <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" /> Payment instructions
                  </p>
                  <p className="text-[11px] text-primary-500 mt-1">Send the exact amount and keep the reference in the payment description.</p>
                  <p className="text-[11px] text-primary-500 mt-0.5">Your plan is activated once the payment is confirmed.</p>
                  {payDetails.length > 0 ? (
                    <dl className="mt-2 grid sm:grid-cols-2 gap-x-4 gap-y-1">
                      {payDetails.map(([label, value]) => (
                        <div key={label} className="flex items-center justify-between gap-2 text-[11px]">
                          <dt className="text-primary-400">{label}</dt>
                          <dd data-no-translate className="font-medium text-primary-800 break-all text-end">{value}</dd>
                        </div>
                      ))}
                    </dl>
                  ) : (
                    <p className="text-[11px] text-primary-400 mt-2">Contact billing support for the payment details.</p>
                  )}
                </div>

                {['pending', 'submitted'].includes(shownRequest.status) && (
                  <form onSubmit={submitPayment} className="mt-3 space-y-2">
                    {shownRequest.status === 'submitted' ? (
                      <div className="flex items-start gap-2 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 text-[11px] text-indigo-700">
                        <Clock3 className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                        <span>
                          Payment submitted. An administrator will confirm it.
                          {shownRequest.transaction_reference ? (
                            <> <span data-no-translate className="font-semibold">{shownRequest.transaction_reference}</span></>
                          ) : null}
                        </span>
                      </div>
                    ) : (
                      <>
                        <div className="grid sm:grid-cols-2 gap-2">
                          <div>
                            <label htmlFor="tx-reference" className="block text-[10px] uppercase tracking-wide text-primary-400 mb-1">Transaction reference</label>
                            <input
                              id="tx-reference"
                              value={txReference}
                              onChange={(e) => setTxReference(e.target.value)}
                              maxLength={200}
                              className="w-full px-3 py-2 border border-primary-200 rounded-lg text-xs text-primary-900 placeholder:text-primary-300 outline-none focus:ring-2 focus:ring-primary-600"
                              placeholder="e.g. 742198"
                            />
                          </div>
                          <div>
                            <label htmlFor="tx-note" className="block text-[10px] uppercase tracking-wide text-primary-400 mb-1">Optional note</label>
                            <input
                              id="tx-note"
                              value={txNote}
                              onChange={(e) => setTxNote(e.target.value)}
                              maxLength={2000}
                              className="w-full px-3 py-2 border border-primary-200 rounded-lg text-xs text-primary-900 placeholder:text-primary-300 outline-none focus:ring-2 focus:ring-primary-600"
                              placeholder="Anything we should know?"
                            />
                          </div>
                        </div>
                        <div className="flex flex-wrap items-center gap-2">
                          <button type="submit" disabled={submitting} className="btn-primary text-xs py-2 inline-flex items-center gap-2 disabled:opacity-60">
                            {submitting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <ShieldCheck className="w-3.5 h-3.5" />}
                            Submit for verification
                          </button>
                          <button
                            type="button"
                            onClick={() => cancelRequest(shownRequest)}
                            disabled={cancellingId === shownRequest.id}
                            className="text-xs text-primary-400 hover:text-red-600 px-2 py-2"
                          >
                            {cancellingId === shownRequest.id ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : 'Cancel request'}
                          </button>
                        </div>
                      </>
                    )}
                  </form>
                )}
              </div>
            )}
          </div>
        )}

        <div className="bg-white rounded-2xl border border-primary-100 p-5 mb-6">
          <h2 className="text-sm font-semibold text-primary-900 mb-3">Pending requests</h2>
          {!me?.requests?.length ? (
            <p className="text-xs text-primary-400">No payment requests yet.</p>
          ) : (
            <div className="space-y-2">
              {me.requests.map((request) => (
                <div key={request.id} className="flex flex-wrap items-center gap-3 rounded-xl border border-primary-100 px-3 py-2.5">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <code className="text-xs font-semibold text-primary-900">{request.reference}</code>
                      <StatusBadge status={request.status} />
                    </div>
                    <p className="text-[10px] text-primary-400 mt-0.5">
                      {request.plan === 'pro' ? 'Pro' : 'Enterprise'} · {request.method === 'cib' ? 'CIB card' : request.method === 'edahabia' ? 'Edahabia card' : 'PayPal'} · {formatMoney(request.amount, request.currency)} · {formatDate(request.created_at, locale)}
                    </p>
                    {request.transaction_reference && (
                      <p className="text-[10px] text-primary-400 mt-0.5">
                        Transaction reference: <span data-no-translate className="text-primary-700 font-medium">{request.transaction_reference}</span>
                      </p>
                    )}
                  </div>
                  {['pending', 'submitted'].includes(request.status) && (
                    <button
                      type="button"
                      onClick={() => cancelRequest(request)}
                      disabled={cancellingId === request.id}
                      className="inline-flex items-center gap-1.5 text-[11px] font-medium text-primary-500 hover:text-red-600 disabled:opacity-50"
                    >
                      {cancellingId === request.id ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <XCircle className="w-3.5 h-3.5" />}
                      Cancel request
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {me?.is_admin && (
          <div className="bg-white rounded-2xl border border-primary-100 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <div>
                <h2 className="text-sm font-semibold text-primary-900 flex items-center gap-1.5">
                  <BadgeCheck className="w-4 h-4 text-accent-600" /> Admin
                </h2>
                <p className="text-[11px] text-primary-400 mt-0.5">Confirm a payment after checking the transaction reference.</p>
              </div>
              {me.admin_key_configured && (
                <div>
                  <label htmlFor="admin-key" className="block text-[10px] uppercase tracking-wide text-primary-400 mb-1">Administrator key</label>
                  <input
                    id="admin-key"
                    type="password"
                    value={adminKey}
                    onChange={(e) => setAdminKey(e.target.value)}
                    placeholder="X-Admin-Key"
                    className="px-3 py-1.5 border border-primary-200 rounded-lg text-xs text-primary-900 outline-none focus:ring-2 focus:ring-primary-600 w-[220px]"
                  />
                </div>
              )}
            </div>

            {adminLoading ? (
              <p className="text-xs text-primary-400 flex items-center gap-2"><Loader2 className="w-3.5 h-3.5 animate-spin" /> Loading open requests…</p>
            ) : adminRequests.length === 0 ? (
              <p className="text-xs text-primary-400">No open requests.</p>
            ) : (
              <div className="space-y-2">
                {adminRequests.map((request) => (
                  <div key={request.id} className="flex flex-wrap items-center gap-3 rounded-xl border border-primary-100 px-3 py-2.5">
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <code className="text-xs font-semibold text-primary-900">{request.reference}</code>
                        <StatusBadge status={request.status} />
                      </div>
                      <p className="text-[10px] text-primary-400 mt-0.5">
                        <span data-no-translate>{request.member?.full_name || request.member?.username || '—'}</span>
                        {' · '}
                        {request.plan === 'pro' ? 'Pro' : 'Enterprise'} · {formatMoney(request.amount, request.currency)} · {formatDate(request.created_at, locale)}
                      </p>
                      {request.transaction_reference && (
                        <p className="text-[10px] text-primary-400 mt-0.5">
                          Transaction reference: <span data-no-translate className="text-primary-700 font-medium">{request.transaction_reference}</span>
                        </p>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => confirmPayment(request)}
                        disabled={confirmingId === request.id}
                        className="btn-primary text-[11px] py-1.5 px-2.5 inline-flex items-center gap-1.5 disabled:opacity-60"
                      >
                        {confirmingId === request.id ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Check className="w-3.5 h-3.5" />}
                        Confirm payment
                      </button>
                      <button
                        type="button"
                        onClick={() => rejectPayment(request)}
                        disabled={confirmingId === request.id}
                        className="text-[11px] font-medium text-primary-400 hover:text-red-600 px-1.5 py-1.5 disabled:opacity-50"
                      >
                        Reject
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
