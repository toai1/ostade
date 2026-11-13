import { getLang, localeFor } from './locale'

export function initials(name) {
  const parts = (name || '').trim().split(/\s+/).filter(Boolean)
  if (parts.length === 0) return 'M'
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

const AVATAR_COLORS = [
  'bg-primary-700',
  'bg-accent-600',
  'bg-emerald-700',
  'bg-rose-700',
  'bg-indigo-700',
  'bg-teal-700',
  'bg-amber-700',
]

export function avatarColor(seed) {
  const key = seed || 'ostade'
  let hash = 0
  for (let i = 0; i < key.length; i += 1) hash = (hash * 31 + key.charCodeAt(i)) % 997
  return AVATAR_COLORS[hash % AVATAR_COLORS.length]
}

export function timeAgo(value) {
  if (!value) return ''
  const lang = getLang()
  const then = new Date(value + (value.endsWith('Z') ? '' : 'Z')).getTime()
  const diff = Date.now() - then
  const mins = Math.round(diff / 60000)
  if (mins < 1) return lang === 'ar' ? 'الآن' : lang === 'fr' ? 'à l’instant' : 'just now'
  if (mins < 60) {
    if (lang === 'ar') return mins === 1 ? 'منذ دقيقة' : mins === 2 ? 'منذ دقيقتين' : mins <= 10 ? `منذ ${mins} دقائق` : `منذ ${mins} دقيقة`
    if (lang === 'fr') return `il y a ${mins} min`
    return `${mins}m ago`
  }
  const hours = Math.round(mins / 60)
  if (hours < 24) {
    if (lang === 'ar') return hours === 1 ? 'منذ ساعة' : hours === 2 ? 'منذ ساعتين' : hours <= 10 ? `منذ ${hours} ساعات` : `منذ ${hours} ساعة`
    if (lang === 'fr') return `il y a ${hours} h`
    return `${hours}h ago`
  }
  const days = Math.round(hours / 24)
  if (days < 7) {
    if (lang === 'ar') return days === 1 ? 'منذ يوم' : days === 2 ? 'منذ يومين' : days <= 10 ? `منذ ${days} أيام` : `منذ ${days} يومًا`
    if (lang === 'fr') return `il y a ${days} j`
    return `${days}d ago`
  }
  return new Date(then).toLocaleDateString(localeFor(lang), { day: 'numeric', month: 'short', year: 'numeric' })
}

export function formatBytes(bytes) {
  if (!bytes) return '0 KB'
  const units = ['B', 'KB', 'MB', 'GB']
  let i = 0
  let value = bytes
  while (value >= 1024 && i < units.length - 1) {
    value /= 1024
    i += 1
  }
  return `${value.toFixed(value >= 10 || i === 0 ? 0 : 1)} ${units[i]}`
}

export function fileKind(name = '') {
  const ext = name.split('.').pop().toLowerCase()
  if (['pdf'].includes(ext)) return 'PDF'
  if (['doc', 'docx'].includes(ext)) return 'Word'
  if (['xls', 'xlsx'].includes(ext)) return 'Excel'
  if (['zip'].includes(ext)) return 'ZIP'
  if (['jpg', 'jpeg', 'png', 'webp', 'tiff', 'bmp'].includes(ext)) return 'Image'
  if (['txt', 'md'].includes(ext)) return 'Text'
  return ext ? ext.toUpperCase() : 'File'
}
