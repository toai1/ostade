export const LANGUAGES = [
  { code: 'en', label: 'English', short: 'EN', dir: 'ltr' },
  { code: 'fr', label: 'Français', short: 'FR', dir: 'ltr' },
  { code: 'ar', label: 'العربية', short: 'AR', dir: 'rtl' },
]

const STORAGE_KEY = 'mizan_lang'

function normalize(code) {
  const value = String(code || '').toLowerCase()
  if (value.startsWith('fr')) return 'fr'
  if (value.startsWith('ar')) return 'ar'
  if (value.startsWith('en')) return 'en'
  return null
}

export function getLang() {
  if (typeof window === 'undefined') return 'en'
  try {
    const stored = normalize(window.localStorage.getItem(STORAGE_KEY))
    if (stored) return stored
  } catch {}
  const fromBrowser = normalize(navigator.language || (navigator.languages || [])[0])
  return fromBrowser || 'en'
}

export function localeFor(lang = getLang()) {
  if (lang === 'fr') return 'fr-FR'
  if (lang === 'ar') return 'ar-DZ'
  return 'en-GB'
}

export function applyDocumentLang(lang = getLang()) {
  if (typeof document === 'undefined') return
  const dir = lang === 'ar' ? 'rtl' : 'ltr'
  document.documentElement.lang = lang
  document.documentElement.dir = dir
  document.body?.setAttribute('data-lang', lang)
}

export function setLang(lang) {
  const value = normalize(lang) || 'en'
  if (typeof window !== 'undefined') {
    try {
      window.localStorage.setItem(STORAGE_KEY, value)
    } catch {}
    applyDocumentLang(value)
    window.dispatchEvent(new CustomEvent('mizan-lang', { detail: value }))
  }
  return value
}
