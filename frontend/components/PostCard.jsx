'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'
import { Heart, MessageSquare, Trash2, Loader2, Send, MapPin, Download, FileText, Image as ImageIcon, File as FileIcon, Smile } from 'lucide-react'
import { api, getToken, downloadFile } from '@/lib/api'
import { initials, avatarColor, timeAgo, formatBytes } from '@/lib/ui'

const EMOJIS = ['👏', '⚖️', '🙏', '💡', '👀', '🤝', '✅', '🔥', '👍', '😅']

function fileIcon(kind) {
  if (kind === 'image') return ImageIcon
  if (kind === 'pdf') return FileText
  return FileIcon
}

export default function PostCard({ post, currentUser, onDeleted }) {
  const [liked, setLiked] = useState(post.liked)
  const [likeCount, setLikeCount] = useState(post.like_count)
  const [showComments, setShowComments] = useState(false)
  const [comments, setComments] = useState(null)
  const [commentBody, setCommentBody] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [commentCount, setCommentCount] = useState(post.comment_count)
  const [imageUrls, setImageUrls] = useState({})
  const isGuest = currentUser?.role === 'guest'

  // Fetch auth-protected images and render them as local blobs.
  useEffect(() => {
    const images = (post.attachments || []).filter((a) => a.kind === 'image')
    if (images.length === 0) return
    let cancelled = false
    images.forEach(async (att) => {
      try {
        const res = await fetch(att.url, { headers: getToken() ? { Authorization: `Bearer ${getToken()}` } : {} })
        if (!res.ok) return
        const blob = await res.blob()
        if (!cancelled) setImageUrls((prev) => ({ ...prev, [att.id]: URL.createObjectURL(blob) }))
      } catch {}
    })
    return () => { cancelled = true }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [post.attachments])

  const toggleLike = async () => {
    try {
      const data = await api(`/api/feed/${post.id}/like`, { method: 'POST' })
      setLiked(data.liked)
      setLikeCount(data.like_count)
    } catch (err) {
      setError(err.message)
    }
  }

  const openComments = async () => {
    const next = !showComments
    setShowComments(next)
    if (next && comments === null) {
      try {
        const data = await api(`/api/feed/${post.id}/comments`)
        setComments(data.comments)
      } catch (err) {
        setError(err.message)
        setComments([])
      }
    }
  }

  const submitComment = async (e) => {
    e.preventDefault()
    if (!commentBody.trim()) return
    setBusy(true)
    setError('')
    try {
      const data = await api(`/api/feed/${post.id}/comments`, {
        method: 'POST',
        body: { body: commentBody.trim() },
      })
      setComments((prev) => [...(prev || []), data.comment])
      setCommentCount((c) => c + 1)
      setCommentBody('')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const remove = async () => {
    if (!window.confirm('Delete this post and its comments?')) return
    setBusy(true)
    try {
      await api(`/api/feed/${post.id}`, { method: 'DELETE' })
      onDeleted?.(post.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const author = post.author
  if (!author) return null
  const isMine = currentUser?.username === author.username
  const images = (post.attachments || []).filter((a) => a.kind === 'image')
  const files = (post.attachments || []).filter((a) => a.kind !== 'image')

  return (
    <article className="bg-white rounded-xl border border-primary-100 p-6">
      <header className="flex items-start gap-3">
        <Link href={`/lawyers?u=${author.username}`} className={`w-11 h-11 rounded-full ${avatarColor(author.username)} text-white text-sm font-semibold flex items-center justify-center shrink-0`}>
          {initials(author.full_name)}
        </Link>
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-x-2">
            <Link href={`/lawyers?u=${author.username}`} className="font-semibold text-primary-900 hover:underline truncate" data-no-translate>
              {author.full_name}
            </Link>
            {isMine && <span className="text-[10px] uppercase tracking-wide bg-accent-100 text-accent-800 px-1.5 py-0.5 rounded">you</span>}
            <span className="text-primary-300">·</span>
            <span className="text-xs text-primary-400">{timeAgo(post.created_at)}</span>
          </div>
          <p className="text-xs text-primary-500 truncate" data-no-translate>
            {author.headline}
            {author.jurisdiction ? ` · ${author.jurisdiction}` : ''}
            {author.location ? <span className="inline-flex items-center gap-1"> · <MapPin className="w-3 h-3" />{author.location}</span> : null}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[11px] font-medium bg-primary-50 text-primary-700 px-2 py-1 rounded-full whitespace-nowrap">{post.category}</span>
          {isMine && (
            <button onClick={remove} disabled={busy} className="p-1.5 text-primary-300 hover:text-red-600 transition-colors" title="Delete post">
              <Trash2 className="w-4 h-4" />
            </button>
          )}
        </div>
      </header>

      <div className="mt-4" data-no-translate>
        {post.title && <h3 className="font-serif text-lg font-semibold text-primary-900 mb-2">{post.title}</h3>}
        <p className="text-primary-700 leading-relaxed whitespace-pre-wrap text-sm">{post.body}</p>
      </div>

      {(images.length > 0 || files.length > 0) && (
        <div className="mt-4 space-y-3">
          {images.length > 0 && (
            <div className={`grid gap-2 ${images.length === 1 ? 'grid-cols-1 max-w-md' : 'grid-cols-2 sm:grid-cols-3'}`}>
              {images.map((att) => (
                <div key={att.id} className="bg-primary-50/50 rounded-lg overflow-hidden border border-primary-50 aspect-square flex items-center justify-center">
                  {imageUrls[att.id] ? (
                    <a href={imageUrls[att.id]} target="_blank" rel="noreferrer" className="block w-full h-full">
                      <img src={imageUrls[att.id]} alt={att.filename} className="w-full h-full object-cover hover:opacity-90 transition-opacity" />
                    </a>
                  ) : (
                    <div className="flex items-center gap-2 text-primary-300 text-xs"><ImageIcon className="w-4 h-4" /> Loading…</div>
                  )}
                </div>
              ))}
            </div>
          )}

          {files.length > 0 && (
            <ul className="space-y-1.5">
              {files.map((att) => {
                const Icon = fileIcon(att.kind)
                return (
                  <li key={att.id}>
                    <button
                      onClick={() => downloadFile(att.url, att.filename).catch((e) => setError(e.message))}
                      className="w-full flex items-center gap-3 bg-primary-50/60 hover:bg-primary-50 border border-primary-50 rounded-lg px-3 py-2 text-left transition-colors"
                    >
                      <span className="w-8 h-8 rounded-lg bg-white border border-primary-100 flex items-center justify-center shrink-0">
                        <Icon className="w-4 h-4 text-primary-600" />
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="block text-xs font-medium text-primary-900 truncate" data-no-translate>{att.filename}</span>
                        <span className="block text-[10px] text-primary-400">{att.kind.toUpperCase()} · {formatBytes(att.size)}</span>
                      </span>
                      <Download className="w-4 h-4 text-primary-300 shrink-0" />
                    </button>
                  </li>
                )
              })}
            </ul>
          )}
        </div>
      )}

      {error && <p className="text-xs text-red-600 mt-3">{error}</p>}

      <footer className="mt-5 pt-4 border-t border-primary-50 flex items-center gap-4">
        {isGuest ? (
          <div className="flex items-center gap-4 text-sm">
            <span className="flex items-center gap-1.5 text-primary-300" title="Only lawyers can endorse">
              <Heart className="w-4 h-4" /> {likeCount > 0 ? likeCount : ''}
            </span>
            <span className="flex items-center gap-1.5 text-primary-300" title="Only lawyers can reply">
              <MessageSquare className="w-4 h-4" /> {commentCount > 0 ? commentCount : ''}
            </span>
            <Link href="/register" className="text-[11px] text-primary-500 hover:text-primary-800">Join as a lawyer to endorse or reply</Link>
          </div>
        ) : (
          <>
            <button
              onClick={toggleLike}
              className={`flex items-center gap-1.5 text-sm font-medium transition-colors ${liked ? 'text-accent-600' : 'text-primary-400 hover:text-primary-700'}`}
            >
              <Heart className={`w-4 h-4 ${liked ? 'fill-current' : ''}`} />
              {likeCount > 0 ? likeCount : ''} {liked ? 'Endorsed' : 'Endorse'}
            </button>
            <button onClick={openComments} className="flex items-center gap-1.5 text-sm font-medium text-primary-400 hover:text-primary-700 transition-colors">
              <MessageSquare className="w-4 h-4" />
              {commentCount > 0 ? commentCount : ''} Comment
            </button>
          </>
        )}
      </footer>

      {showComments && !isGuest && (
        <div className="mt-4 space-y-3">
          {comments === null ? (
            <p className="text-xs text-primary-400">Loading comments…</p>
          ) : comments.length === 0 ? (
            <p className="text-xs text-primary-400">No comments yet — be the first to reply.</p>
          ) : (
            comments.map((comment) => (
              <div key={comment.id} className="flex gap-2.5">
                <span className={`w-8 h-8 rounded-full ${avatarColor(comment.author?.username)} text-white text-[11px] font-semibold flex items-center justify-center shrink-0`}>
                  {initials(comment.author?.full_name)}
                </span>
                <div className="bg-primary-50/70 rounded-lg px-3 py-2 flex-1">
                  <div className="flex items-center gap-2">
                    <Link href={`/lawyers?u=${comment.author?.username}`} className="text-xs font-semibold text-primary-900 hover:underline" data-no-translate>
                      {comment.author?.full_name}
                    </Link>
                    <span className="text-[10px] text-primary-400">{timeAgo(comment.created_at)}</span>
                  </div>
                  <p className="text-sm text-primary-700 mt-0.5" data-no-translate>{comment.body}</p>
                </div>
              </div>
            ))
          )}

          <div className="flex flex-wrap items-center gap-1 pt-1">
            <Smile className="w-3.5 h-3.5 text-primary-300 mr-0.5" />
            {EMOJIS.map((emoji) => (
              <button
                key={emoji}
                type="button"
                onClick={() => setCommentBody((v) => `${v}${emoji}`)}
                className="text-base leading-none hover:scale-125 transition-transform px-0.5"
                title={`Add ${emoji}`}
              >
                {emoji}
              </button>
            ))}
          </div>

          <form onSubmit={submitComment} className="flex items-center gap-2">
            <input
              value={commentBody}
              onChange={(e) => setCommentBody(e.target.value)}
              placeholder="Add a professional reply…"
              className="flex-1 px-3 py-2 text-sm border border-primary-200 rounded-lg focus:ring-2 focus:ring-primary-600 focus:border-primary-600 outline-none"
            />
            <button type="submit" disabled={busy || !commentBody.trim()} className="btn-primary py-2 px-3 disabled:opacity-50">
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
            </button>
          </form>
        </div>
      )}
    </article>
  )
}
