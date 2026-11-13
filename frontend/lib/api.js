'use client'

const BASE = process.env.NEXT_PUBLIC_API_URL || ''
const TOKEN_KEY = 'mizan_token'
const USER_KEY = 'mizan_user'

export function getToken() {
  if (typeof window === 'undefined') return null
  return window.localStorage.getItem(TOKEN_KEY)
}

export function getStoredUser() {
  if (typeof window === 'undefined') return null
  try {
    return JSON.parse(window.localStorage.getItem(USER_KEY) || 'null')
  } catch {
    return null
  }
}

export function setSession(token, user) {
  if (typeof window === 'undefined') return
  window.localStorage.setItem(TOKEN_KEY, token)
  window.localStorage.setItem(USER_KEY, JSON.stringify(user || null))
}

export function setStoredUser(user) {
  if (typeof window === 'undefined') return
  window.localStorage.setItem(USER_KEY, JSON.stringify(user || null))
}

export function clearSession() {
  if (typeof window === 'undefined') return
  window.localStorage.removeItem(TOKEN_KEY)
  window.localStorage.removeItem(USER_KEY)
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

export async function api(path, { method = 'GET', body, formData, auth = true, headers: extraHeaders, signal } = {}) {
  const headers = { ...(extraHeaders || {}) }
  const token = getToken()
  if (auth && token) headers.Authorization = `Bearer ${token}`

  let payload
  if (formData) {
    payload = formData
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }

  let res
  try {
    res = await fetch(`${BASE}${path}`, { method, headers, body: payload, signal })
  } catch {
    throw new ApiError('Cannot reach the Ostade engine. Is it running?', 0)
  }

  if (res.status === 401 && auth) {
    clearSession()
    throw new ApiError('Your session expired. Please sign in again.', 401)
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const data = await res.json()
      if (Array.isArray(data?.detail)) {
        const readable = data.detail
          .map((item) => {
            const field = Array.isArray(item?.loc)
              ? item.loc.filter((part) => part !== 'body' && part !== 'query').join('.')
              : ''
            const message = item?.msg || 'Invalid value'
            return field ? `${field}: ${message}` : message
          })
          .filter(Boolean)
        if (readable.length) detail = readable.join(' · ')
      } else if (data?.detail) {
        detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
      }
    } catch {}
    throw new ApiError(detail, res.status)
  }

  if (res.status === 204) return null
  const contentType = res.headers.get('content-type') || ''
  return contentType.includes('application/json') ? res.json() : res
}

/** Download a protected file with the auth header and hand it to the browser. */
export async function downloadFile(path, filename) {
  const token = getToken()
  const res = await fetch(`${BASE}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  if (!res.ok) throw new ApiError('Download failed', res.status)

  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename || 'download'
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
