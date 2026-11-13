'use client'

import { useEffect, useRef, useState, useCallback } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { Loader2, Send, MessageCircle, ArrowLeft, ShieldCheck, UserSearch, Scale } from 'lucide-react'
import { api, getStoredUser, getToken } from '@/lib/api'
import { initials, avatarColor, timeAgo } from '@/lib/ui'

export default function Messages() {
  const router = useRouter()
  const [me, setMe] = useState(null)
  const [conversations, setConversations] = useState([])
  const [peer, setPeer] = useState(null)
  const [messages, setMessages] = useState(null)
  const [draft, setDraft] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const threadRef = useRef(null)

  useEffect(() => {
    if (!getToken()) {
      router.replace('/login')
      return
    }
    setMe(getStoredUser())
    loadConversations()
    const wanted = new URLSearchParams(window.location.search).get('u')
    if (wanted) openThread(wanted)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (threadRef.current) threadRef.current.scrollTop = threadRef.current.scrollHeight
  }, [messages])

  const loadConversations = useCallback(() => {
    api('/api/messages/conversations')
      .then((d) => setConversations(d.conversations || []))
      .catch((err) => { if (err.status === 401) router.replace('/login') })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [router])

  const openThread = async (username) => {
    setError('')
    setPeer({ username, full_name: '…' })
    setMessages(null)
    try {
      const data = await api(`/api/messages/${username}`)
      setPeer(data.peer)
      setMessages(data.messages)
      loadConversations()
    } catch (err) {
      setError(err.message)
      setPeer(null)
    }
  }

  const send = async (e) => {
    e.preventDefault()
    if (!draft.trim() || !peer) return
    setSending(true)
    setError('')
    try {
      await api('/api/messages', { method: 'POST', body: { recipient: peer.username, body: draft.trim() } })
      setDraft('')
      const data = await api(`/api/messages/${peer.username}`)
      setMessages(data.messages)
      loadConversations()
    } catch (err) {
      setError(err.message)
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="bg-gradient-hero min-h-screen py-8">
      <div className="container mx-auto px-4 max-w-5xl">
        <div className="mb-5">
          <h1 className="text-3xl font-serif font-bold text-primary-900 flex items-center gap-2">
            <MessageCircle className="w-6 h-6 text-accent-600" /> Messages
          </h1>
          <p className="text-primary-500 text-sm mt-1">
            Direct conversations with lawyers. Guests can write to any lawyer here.
          </p>
        </div>

        {error && <div className="bg-red-50 border border-red-100 text-red-700 text-sm rounded-lg p-3 mb-4">{error}</div>}

        <div className="grid md:grid-cols-[280px_1fr] gap-5">
          <aside className={`bg-white rounded-xl border border-primary-100 p-4 h-[560px] overflow-y-auto ${peer ? 'hidden md:block' : ''}`}>
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-semibold text-sm text-primary-900">Conversations</h2>
              <Link href="/directory" className="text-xs text-primary-500 hover:text-primary-800 flex items-center gap-1">
                <UserSearch className="w-3 h-3" /> Find
              </Link>
            </div>
            {conversations.length === 0 ? (
              <div className="text-center py-10">
                <Scale className="w-6 h-6 text-primary-200 mx-auto mb-2" />
                <p className="text-xs text-primary-500 leading-relaxed">No conversations yet.</p>
                <Link href="/directory" className="text-xs text-primary-700 hover:underline mt-2 inline-block">Find a lawyer to message →</Link>
              </div>
            ) : (
              <ul className="space-y-1">
                {conversations.map((c) => (
                  <li key={c.peer.username}>
                    <button
                      onClick={() => openThread(c.peer.username)}
                      className={`w-full flex items-center gap-2.5 px-2.5 py-2.5 rounded-lg text-left transition-colors ${peer?.username === c.peer.username ? 'bg-primary-50' : 'hover:bg-primary-50/60'}`}
                    >
                      <span className={`relative w-9 h-9 rounded-full ${c.peer.role === 'guest' ? 'bg-primary-400' : avatarColor(c.peer.username)} text-white text-[11px] font-semibold flex items-center justify-center shrink-0`}>
                        {c.peer.role === 'guest' ? 'G' : initials(c.peer.full_name)}
                        {c.unread > 0 && (
                          <span className="absolute -top-1 -right-1 min-w-[16px] h-4 px-0.5 rounded-full bg-accent-500 text-primary-950 text-[9px] font-bold flex items-center justify-center">
                            {c.unread}
                          </span>
                        )}
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="block text-xs font-semibold text-primary-900 truncate" data-no-translate>{c.peer.full_name}</span>
                        <span className={`block text-[11px] truncate ${c.unread > 0 ? 'text-primary-700 font-medium' : 'text-primary-400'}`}>
                          {c.outgoing ? 'You: ' : ''}<span data-no-translate>{c.last_message}</span>
                        </span>
                      </span>
                      <span className="text-[10px] text-primary-300 shrink-0">{timeAgo(c.last_at)}</span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </aside>

          <section className="bg-white rounded-xl border border-primary-100 flex flex-col h-[560px] overflow-hidden">
            {!peer ? (
              <div className="flex-1 flex flex-col items-center justify-center gap-3 text-center px-6">
                <MessageCircle className="w-8 h-8 text-primary-200" />
                <p className="text-primary-700 font-medium">Select a conversation</p>
                <p className="text-xs text-primary-400">or <Link href="/directory" className="text-primary-700 hover:underline">find a colleague</Link> to start one.</p>
              </div>
            ) : (
              <>
                <header className="flex items-center gap-3 px-4 py-3 border-b border-primary-50">
                  <button onClick={() => setPeer(null)} className="md:hidden p-1.5 rounded-lg hover:bg-primary-50 text-primary-500">
                    <ArrowLeft className="w-4 h-4" />
                  </button>
                  <span className={`w-9 h-9 rounded-full ${peer.role === 'guest' ? 'bg-primary-400' : avatarColor(peer.username)} text-white text-[11px] font-semibold flex items-center justify-center`}>
                    {peer.role === 'guest' ? 'G' : initials(peer.full_name)}
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-semibold text-primary-900 truncate" data-no-translate>{peer.full_name}</p>
                    <p className="text-[11px] text-primary-400 truncate" data-no-translate>{peer.role === 'guest' ? 'Guest member' : peer.headline}</p>
                  </div>
                  {peer.role !== 'guest' && (
                    <Link href={`/lawyers?u=${peer.username}`} className="text-xs btn-secondary py-1.5 px-3">Profile</Link>
                  )}
                </header>

                <div ref={threadRef} className="flex-1 overflow-y-auto px-4 py-4 space-y-3">
                  {messages === null ? (
                    <div className="flex items-center justify-center h-full text-primary-400">
                      <Loader2 className="w-4 h-4 animate-spin mr-2" /> Loading…
                    </div>
                  ) : messages.length === 0 ? (
                    <div className="h-full flex items-center justify-center">
                      <p className="text-xs text-primary-400">Say hello — this conversation is private between you both.</p>
                    </div>
                  ) : (
                    messages.map((m) => (
                      <div key={m.id} className={`flex ${m.outgoing ? 'justify-end' : 'justify-start'}`}>
                        <div className={`max-w-[75%] rounded-2xl px-3.5 py-2 ${m.outgoing ? 'bg-primary-800 text-white rounded-br-md' : 'bg-primary-50/80 text-primary-800 rounded-bl-md'}`}>
                          <p className="text-sm whitespace-pre-wrap break-words" data-no-translate>{m.body}</p>
                          <p className={`text-[10px] mt-1 text-right ${m.outgoing ? 'text-primary-300' : 'text-primary-400'}`}>{timeAgo(m.created_at)}</p>
                        </div>
                      </div>
                    ))
                  )}
                </div>

                <form onSubmit={send} className="flex items-center gap-2 border-t border-primary-50 p-3">
                  <input
                    value={draft}
                    onChange={(e) => setDraft(e.target.value)}
                    placeholder="Write a message…"
                    className="flex-1 px-3 py-2.5 text-sm border border-primary-200 rounded-lg focus:ring-2 focus:ring-primary-600 focus:border-primary-600 outline-none"
                  />
                  <button type="submit" disabled={sending || !draft.trim()} className="btn-primary py-2.5 px-3.5 disabled:opacity-50">
                    {sending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                  </button>
                </form>
              </>
            )}
          </section>
        </div>
      </div>
    </div>
  )
}
