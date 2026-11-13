'use client'

import { useCallback, useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import {
  Check,
  Loader2,
  MapPin,
  BadgeCheck,
  Scale,
  FolderLock,
  Pencil,
  MessageCircle,
  MessageSquare,
  Send,
  ShieldCheck,
  Star,
} from 'lucide-react'
import { api, getStoredUser, getToken } from '@/lib/api'
import { initials, avatarColor, timeAgo } from '@/lib/ui'
import PostCard from '@/components/PostCard'

function StarRow({ value, size = 'h-3.5 w-3.5' }) {
  return (
    <span className="inline-flex items-center gap-0.5">
      {[1, 2, 3, 4, 5].map((star) => (
        <Star
          key={star}
          className={`${size} ${star <= Math.round(value || 0) ? 'fill-accent-400 text-accent-500' : 'text-primary-200'}`}
        />
      ))}
    </span>
  )
}

export default function LawyerProfile() {
  const router = useRouter()
  const [handle, setHandle] = useState(null)
  const [lawyer, setLawyer] = useState(null)
  const [posts, setPosts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [me, setMe] = useState(null)

  const [reviews, setReviews] = useState(null)
  const [reviewsLoading, setReviewsLoading] = useState(false)
  const [reviewForm, setReviewForm] = useState({ rating: 0, body: '' })
  const [reviewBusy, setReviewBusy] = useState(false)
  const [reviewError, setReviewError] = useState('')
  const [reviewNotice, setReviewNotice] = useState('')
  const [replyDraft, setReplyDraft] = useState({})
  const [replyBusy, setReplyBusy] = useState(null)

  useEffect(() => {
    if (!getToken()) {
      router.replace('/login')
      return
    }
    const current = getStoredUser()
    setMe(current)
    const requested = new URLSearchParams(window.location.search).get('u')
    setHandle(requested || current?.username || null)
  }, [router])

  useEffect(() => {
    if (!handle) return
    load(handle)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [handle])

  const loadReviews = useCallback(async (username) => {
    setReviewsLoading(true)
    try {
      const data = await api(`/api/reviews/lawyer/${username}`)
      setReviews(data)
      if (data?.mine) {
        setReviewForm({ rating: data.mine.rating || 0, body: data.mine.body || '' })
      } else {
        setReviewForm({ rating: 0, body: '' })
      }
      setReviewError('')
    } catch (err) {
      if (err.status !== 404) setReviewError(err.message)
      setReviews(null)
    } finally {
      setReviewsLoading(false)
    }
  }, [])

  const load = async (username) => {
    setLoading(true)
    setError('')
    try {
      const data = await api(`/api/lawyers/${username}`)
      setLawyer(data.lawyer)
      setPosts(data.posts)
      loadReviews(username)
    } catch (err) {
      if (err.status === 401) router.replace('/login')
      else setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const submitReview = async (event) => {
    event.preventDefault()
    setReviewError('')
    setReviewNotice('')
    if (reviewForm.rating < 1) {
      setReviewError('Choose a rating from 1 to 5 stars.')
      return
    }
    setReviewBusy(true)
    try {
      await api(`/api/reviews/lawyer/${handle}`, {
        method: 'POST',
        body: { rating: reviewForm.rating, body: reviewForm.body.trim() },
      })
      await loadReviews(handle)
      setReviewNotice('Your review is saved. Verified reviews come from real matters.')
    } catch (err) {
      setReviewError(err.message)
    } finally {
      setReviewBusy(false)
    }
  }

  const submitReply = async (review) => {
    const reply = (replyDraft[review.id] ?? review.reply ?? '').trim()
    setReplyBusy(review.id)
    setReviewError('')
    try {
      await api(`/api/reviews/${review.id}/reply`, { method: 'POST', body: { reply } })
      setReplyDraft((prev) => ({ ...prev, [review.id]: '' }))
      await loadReviews(handle)
      setReviewNotice('Reply published.')
    } catch (err) {
      setReviewError(err.message)
    } finally {
      setReplyBusy(null)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-primary-400">
        <Loader2 className="w-5 h-5 animate-spin mr-2" /> Loading profile…
      </div>
    )
  }

  if (error || !lawyer) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center gap-3">
        <Scale className="w-8 h-8 text-primary-200" />
        <p className="text-primary-700 font-medium">{error || 'Lawyer not found'}</p>
        <Link href="/directory" className="text-sm text-primary-600 hover:underline">Back to the directory</Link>
      </div>
    )
  }

  const hasReviews = (reviews?.count || 0) > 0

  return (
    <div className="bg-gradient-hero min-h-screen py-10">
      <div className="container mx-auto px-4 max-w-4xl">
        <div className="bg-white rounded-2xl border border-primary-100 overflow-hidden">
          <div className="h-24 bg-primary-900 relative">
            <div className="absolute inset-0 opacity-30 bg-gradient-to-r from-accent-500/40 via-transparent to-primary-500/40" />
          </div>
          <div className="px-6 pb-6 pt-5">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-4">
                <span className={`w-20 h-20 rounded-2xl ${avatarColor(lawyer.username)} text-white text-2xl font-semibold flex items-center justify-center ring-4 ring-white shadow-md`}>
                  {initials(lawyer.full_name)}
                </span>
                <div className="pb-1">
                  <h1 className="text-2xl font-serif font-bold text-primary-900" data-no-translate>{lawyer.full_name}</h1>
                  <p className="text-sm text-primary-500" data-no-translate>@{lawyer.username}</p>
                  {hasReviews ? (
                    <p className="mt-1 flex items-center gap-1.5 text-xs text-primary-500">
                      <StarRow value={reviews.verified_average || reviews.average} />
                      <span className="font-semibold text-primary-800">{(reviews.verified_average || reviews.average || 0).toFixed(1)}</span>
                      <span>({reviews.verified_count || 0} verified review{reviews.verified_count === 1 ? '' : 's'})</span>
                    </p>
                  ) : null}
                </div>
              </div>
              {lawyer.is_me ? (
                <div className="flex gap-2 pb-1">
                  <Link href="/dashboard?tab=profile" className="btn-secondary text-sm py-2 flex items-center gap-2">
                    <Pencil className="w-4 h-4" /> Edit profile
                  </Link>
                  <Link href="/dashboard" className="btn-primary text-sm py-2 flex items-center gap-2">
                    <FolderLock className="w-4 h-4" /> Workspace
                  </Link>
                </div>
              ) : (
                <div className="flex items-center gap-2 pb-1">
                  <Link href={`/intake?l=${lawyer.username}`} className="btn-secondary text-sm py-2 flex items-center gap-2">
                    <Send className="w-4 h-4" /> Request a consult
                  </Link>
                  <Link href={`/messages?u=${lawyer.username}`} className="btn-primary text-sm py-2 flex items-center gap-2">
                    <MessageCircle className="w-4 h-4" /> Message
                  </Link>
                </div>
              )}
            </div>

            <p className="mt-4 text-primary-800 font-medium">
              {lawyer.headline === 'Lawyer' ? <span>Lawyer</span> : <span data-no-translate>{lawyer.headline}</span>}
              {lawyer.role === 'guest' ? ' · Guest member' : ''}
            </p>

            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 mt-2 text-sm text-primary-500">
              <span className="flex items-center gap-1"><BadgeCheck className="w-4 h-4 text-accent-600" /> Bar {lawyer.bar_number || '—'}</span>
              <span className="flex items-center gap-1"><Scale className="w-4 h-4 text-primary-400" /> {lawyer.jurisdiction || 'Jurisdiction not set'}</span>
              {lawyer.location && <span className="flex items-center gap-1"><MapPin className="w-4 h-4 text-primary-400" /> <span data-no-translate>{lawyer.location}</span></span>}
            </div>

            {lawyer.bio && <p className="mt-4 text-sm text-primary-700 leading-relaxed" data-no-translate>{lawyer.bio}</p>}

            <div className="flex flex-wrap gap-1.5 mt-4">
              {(lawyer.practice_areas || []).map((area) => (
                <span key={area} className="text-xs bg-primary-50 text-primary-700 px-2.5 py-1 rounded-full" data-no-translate>{area}</span>
              ))}
              {(lawyer.practice_areas || []).length === 0 && (
                <span className="text-xs text-primary-300">Practice areas not set yet</span>
              )}
            </div>

            {(lawyer.firm_name || lawyer.languages?.length > 0 || lawyer.years_experience || lawyer.website) && (
              <div className="mt-5 grid sm:grid-cols-2 gap-3 text-sm">
                {lawyer.firm_name && (
                  <p className="text-primary-700"><span className="text-primary-400 text-xs uppercase tracking-wide block">Firm</span><span data-no-translate>{lawyer.firm_name}</span></p>
                )}
                {lawyer.languages?.length > 0 && (
                  <p className="text-primary-700"><span className="text-primary-400 text-xs uppercase tracking-wide block">Languages</span><span data-no-translate>{lawyer.languages.join(', ')}</span></p>
                )}
                {lawyer.years_experience ? (
                  <p className="text-primary-700"><span className="text-primary-400 text-xs uppercase tracking-wide block">Experience</span>{lawyer.years_experience} {lawyer.years_experience === 1 ? 'year' : 'years'}</p>
                ) : null}
                {lawyer.website && (
                  <p className="text-primary-700"><span className="text-primary-400 text-xs uppercase tracking-wide block">Website</span>
                    <a href={lawyer.website} target="_blank" rel="noreferrer" className="text-primary-600 hover:underline break-all" data-no-translate>{lawyer.website}</a>
                  </p>
                )}
              </div>
            )}

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6">
              {[
                { label: 'Legal posts', value: lawyer.post_count },
                { label: 'Endorsements', value: lawyer.likes_received },
                { label: 'Reviews', value: reviews?.count || 0 },
                { label: 'Jurisdiction', value: lawyer.jurisdiction || '—' },
              ].map((stat) => (
                <div key={stat.label} className="bg-primary-50/60 rounded-xl px-4 py-3">
                  <p className="text-lg font-semibold text-primary-900 truncate">{stat.value}</p>
                  <p className="text-[11px] uppercase tracking-wide text-primary-400">{stat.label}</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="mt-6 bg-white rounded-2xl border border-primary-100 p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-serif font-bold text-primary-900 flex items-center gap-2">
                <MessageSquare className="w-4 h-4 text-primary-400" /> Client reviews
              </h2>
              <p className="text-xs text-primary-500 mt-0.5">
                Verified reviews come from clients on a real Ostade matter. Others are shown but not counted as verified.
              </p>
            </div>
            {hasReviews ? (
              <div className="rounded-xl border border-primary-100 bg-primary-50/60 px-4 py-2 text-center">
                <p className="text-xl font-bold text-primary-900">{(reviews.average || 0).toFixed(1)}</p>
                <StarRow value={reviews.average} />
                <p className="mt-0.5 text-[10px] text-primary-400">
                  {reviews.count} review{reviews.count === 1 ? '' : 's'}
                </p>
              </div>
            ) : null}
          </div>

          {reviewError ? (
            <div className="mt-3 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-[11px] text-red-700">
              {reviewError}
            </div>
          ) : null}
          {reviewNotice ? (
            <div className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-[11px] text-emerald-800">
              {reviewNotice}
            </div>
          ) : null}

          {reviews?.can_review ? (
            <form onSubmit={submitReview} className="mt-4 rounded-xl border border-primary-100 bg-primary-50/30 p-3">
              <p className="text-xs font-semibold text-primary-900">
                {reviews.mine ? 'Update your review' : 'Review this lawyer'}
              </p>
              <div className="mt-1.5 flex items-center gap-1">
                {[1, 2, 3, 4, 5].map((value) => (
                  <button
                    key={value}
                    type="button"
                    onClick={() => setReviewForm((prev) => ({ ...prev, rating: value }))}
                    className="rounded-lg p-0.5 transition-transform hover:scale-110"
                    aria-label={`${value} star${value === 1 ? '' : 's'}`}
                  >
                    <Star className={`h-6 w-6 ${value <= reviewForm.rating ? 'fill-accent-400 text-accent-500' : 'text-primary-200'}`} />
                  </button>
                ))}
                <span className="ms-2 text-[11px] text-primary-500">
                  {reviewForm.rating ? `${reviewForm.rating}/5` : 'Choose a rating'}
                </span>
              </div>
              <textarea
                value={reviewForm.body}
                onChange={(e) => setReviewForm((prev) => ({ ...prev, body: e.target.value }))}
                rows={3}
                maxLength={4000}
                className="mt-2 w-full rounded-lg border border-primary-200 px-3 py-2 text-xs text-primary-900 outline-none focus:ring-2 focus:ring-primary-600"
                placeholder="Communication, clarity of advice, how the matter was handled…"
              />
              <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                <p className="text-[10px] text-primary-400">
                  {reviews.mine ? 'Your review is already published. You can edit it.' : 'Be honest and factual. Defamation is not allowed.'}
                </p>
                <button
                  type="submit"
                  disabled={reviewBusy}
                  className="btn-primary inline-flex items-center gap-1.5 py-1.5 text-[11px] disabled:opacity-50"
                >
                  {reviewBusy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Check className="h-3.5 w-3.5" />}
                  {reviews.mine ? 'Save review' : 'Publish review'}
                </button>
              </div>
            </form>
          ) : null}

          {reviewsLoading && !reviews ? (
            <p className="mt-3 flex items-center gap-2 text-xs text-primary-400">
              <Loader2 className="h-3.5 w-3.5 animate-spin" /> Loading reviews…
            </p>
          ) : !hasReviews ? (
            <p className="mt-4 rounded-xl border border-dashed border-primary-200 bg-primary-50/40 px-4 py-6 text-center text-xs text-primary-500">
              {lawyer.is_me
                ? 'No reviews yet. Clients can review you from their private portal once a matter is closed.'
                : 'No reviews yet. Be the first to share your experience.'}
            </p>
          ) : (
            <ul className="mt-4 space-y-2">
              {reviews.reviews.map((review) => (
                <li key={review.id} className="rounded-xl border border-primary-100 px-3 py-2.5">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="flex flex-wrap items-center gap-1.5 text-xs font-semibold text-primary-900" data-no-translate>
                        {review.author}
                        {review.is_verified ? (
                          <span className="inline-flex items-center gap-0.5 rounded-full border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wide text-emerald-700">
                            <ShieldCheck className="h-2.5 w-2.5" /> Verified
                          </span>
                        ) : null}
                      </p>
                      <p className="mt-0.5 flex items-center gap-1.5 text-[10px] text-primary-400">
                        <StarRow value={review.rating} size="h-3 w-3" />
                        {review.created_at ? timeAgo(review.created_at) : ''}
                      </p>
                    </div>
                  </div>
                  {review.body ? (
                    <p className="mt-1.5 whitespace-pre-line text-xs leading-relaxed text-primary-700" data-no-translate>{review.body}</p>
                  ) : null}

                  {review.reply ? (
                    <div className="mt-2 rounded-lg border-s-2 border-primary-300 bg-primary-50/60 px-2.5 py-2">
                      <p className="text-[10px] font-semibold uppercase tracking-wide text-primary-400">Reply from the lawyer</p>
                      <p className="mt-0.5 whitespace-pre-line text-[11px] text-primary-700" data-no-translate>{review.reply}</p>
                    </div>
                  ) : null}

                  {lawyer.is_me ? (
                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      <input
                        value={replyDraft[review.id] ?? ''}
                        onChange={(e) => setReplyDraft((prev) => ({ ...prev, [review.id]: e.target.value }))}
                        maxLength={2000}
                        className="min-w-0 flex-1 rounded-lg border border-primary-200 px-2.5 py-1.5 text-[11px] text-primary-900 outline-none focus:ring-2 focus:ring-primary-600"
                        placeholder={review.reply ? 'Update your reply…' : 'Reply publicly…'}
                      />
                      <button
                        type="button"
                        onClick={() => submitReply(review)}
                        disabled={replyBusy === review.id}
                        className="inline-flex items-center gap-1 rounded-lg border border-primary-200 px-2.5 py-1.5 text-[11px] font-medium text-primary-700 hover:bg-primary-50 disabled:opacity-50"
                      >
                        {replyBusy === review.id ? <Loader2 className="h-3 w-3 animate-spin" /> : <Send className="h-3 w-3" />}
                        Reply
                      </button>
                    </div>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </div>

        <h2 className="text-lg font-serif font-bold text-primary-900 mt-8 mb-3">Published by {lawyer.full_name.split(' ')[0]}</h2>

        {posts.length === 0 ? (
          <div className="bg-white rounded-xl border border-primary-100 p-10 text-center">
            <p className="text-primary-700 font-medium">No posts yet</p>
            <p className="text-sm text-primary-400 mt-1">
              {lawyer.is_me ? 'Publish your first legal note from the feed or your workspace.' : 'This lawyer has not published anything yet.'}
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {posts.map((post) => (
              <PostCard key={post.id} post={post} currentUser={me} onDeleted={(id) => setPosts((prev) => prev.filter((p) => p.id !== id))} />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
